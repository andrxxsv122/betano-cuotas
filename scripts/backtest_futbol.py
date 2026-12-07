"""Backtest del Prop Lab Fútbol con los partidos de Betano guardados en data/AAAA-MM-DD/*futbol_completo.json.

Para cada selección (props de jugador y Más/Menos de equipo) calcula:
  - resultado real con ESPN (data/estadisticas_futbol), solo partidos terminados;
  - probabilidad del modelo propio usando SOLO partidos anteriores a la fecha (sin fuga de datos);
  - implícita de Betano (y sin margen cuando hay dos lados).
Salida: data/backtest_futbol/filas.csv y resumen.json
"""
import csv
import glob
import json
import os
import sys
from bisect import bisect_left
from collections import defaultdict
from datetime import datetime, timedelta

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from futbol_comun import (LIGAS_EXCLUIR, ROOT, cargar_espn, f, leer_props, minutos, nb_cola,  # noqa: E402
                          prob_sin_margen, sim_equipo, sim_jugador)

OUT = os.path.join(ROOT, "data", "backtest_futbol")
K = {"remates": 6.0, "al_arco": 5.0, "faltas_com": 8.0, "faltas_rec": 6.0, "atajadas": 12.0, "tarjeta": None,
     "corners": 12.0, "tarjetas": 8.0, "faltas": 25.0, "goles": 30.0}
PESO_PRIOR_MIN = 450.0  # minutos de "prior" por posición
PESO_PRIOR_EQ = 4.0     # partidos de "prior" de liga para equipos


def grupo_pos(p):
    p = (p or "").upper()
    if p in ("G", "GK"):
        return "G"
    if p in ("CD", "CB", "LB", "RB", "D", "CD-L", "CD-R", "LWB", "RWB", "SW"):
        return "D"
    if p in ("F", "CF", "ST", "LF", "RF", "SS", "LW", "RW", "CF-L", "CF-R"):
        return "F"
    return "M"


def valor_j(r, col):
    if col == "tarjeta":
        return 1.0 if (f(r["amarillas"]) or 0) + (f(r["rojas"]) or 0) > 0 else 0.0
    return f(r[col]) or 0.0


class Base:
    def __init__(self):
        jug, eq = cargar_espn()
        self.jug, self.eq = jug, eq
        self.por_partido_j = defaultdict(list)
        self.por_jugador = defaultdict(list)
        for r in jug:
            r["_min"] = minutos(r)
            self.por_partido_j[r["partido_id"]].append(r)
            self.por_jugador[r["jugador_id"]].append(r)
        for v in self.por_jugador.values():
            v.sort(key=lambda x: x["fecha"])
        self.por_equipo = defaultdict(list)
        self.por_fecha_eq = defaultdict(list)
        for r in eq:
            r["tarjetas_f"] = (f(r["amarillas_f"]) or 0) + (f(r["rojas_f"]) or 0)
            r["tarjetas_c"] = (f(r["amarillas_c"]) or 0) + (f(r["rojas_c"]) or 0)
            self.por_equipo[(r["liga"], r["equipo"])].append(r)
            self.por_fecha_eq[r["fecha"]].append(r)
        for v in self.por_equipo.values():
            v.sort(key=lambda x: x["fecha"])
        # Priors por posición (tasa por 90) y medias de liga por partido
        acc = defaultdict(lambda: [0.0, 0.0])
        for r in jug:
            g = grupo_pos(r["posicion"])
            for col in ("remates", "al_arco", "faltas_com", "faltas_rec", "atajadas", "tarjeta"):
                acc[(r["liga"], g, col)][0] += valor_j(r, col)
                acc[(r["liga"], g, col)][1] += r["_min"]
                acc[("*", g, col)][0] += valor_j(r, col)
                acc[("*", g, col)][1] += r["_min"]
        self.prior = {k: (v[0] / v[1] * 90 if v[1] else 0) for k, v in acc.items()}
        lg = defaultdict(lambda: defaultdict(list))
        for r in eq:
            for est in ("corners", "tarjetas", "remates", "al_arco", "faltas", "goles"):
                x = f(r[f"{est}_f"]) if est != "tarjetas" else r["tarjetas_f"]
                if x is not None:
                    lg[(r["liga"], int(r["local"]))][est].append(x)
                    lg[("*", int(r["local"]))][est].append(x)
        self.media_liga = {k: {e: sum(v) / len(v) for e, v in d.items() if v} for k, d in lg.items()}

    # ------------------------------------------------------------ partido ESPN
    def buscar_partido(self, local, visita, inicio_iso):
        d0 = datetime.fromisoformat(inicio_iso.replace("Z", "+00:00")).date()
        mejor, ms = None, 0
        for dd in (-1, 0, 1):
            for r in self.por_fecha_eq.get((d0 + timedelta(days=dd)).isoformat(), []):
                if r["local"] != "1":
                    continue
                s = sim_equipo(local, r["equipo"]) + sim_equipo(visita, r["rival"])
                if s > ms:
                    mejor, ms = r, s
        return mejor if ms >= 2.6 else None

    # ------------------------------------------------------------ modelo jugador
    def media_equipo(self, liga, equipo, fecha, campo, local=None, n=10):
        filas = [r for r in self.por_equipo.get((liga, equipo), []) if r["fecha"] < fecha]
        if local is not None:
            filas = [r for r in filas if int(r["local"]) == local]
        filas = filas[-n:]
        xs = [r[campo] if campo.startswith("tarjetas") else f(r[campo]) for r in filas]
        xs = [x for x in xs if x is not None]
        return (sum(xs) / len(xs), len(xs)) if xs else (None, 0)

    def factor_rival(self, liga, rival, fecha, col, rival_local):
        # Qué concede el rival respecto de la media de su liga
        campo = {"remates": "remates_c", "al_arco": "al_arco_c", "faltas_com": "faltas_c",
                 "faltas_rec": "faltas_f", "atajadas": "al_arco_f", "tarjeta": None}[col]
        if not campo:
            return 1.0
        m, n = self.media_equipo(liga, rival, fecha, campo, None, 10)
        base_est = {"remates_c": "remates", "al_arco_c": "al_arco", "faltas_c": "faltas", "faltas_f": "faltas",
                    "al_arco_f": "al_arco"}[campo]
        ml = (self.media_liga.get((liga, 0), {}).get(base_est, 0) + self.media_liga.get((liga, 1), {}).get(base_est, 0)) / 2
        if not m or not ml:
            return 1.0
        w = n / (n + PESO_PRIOR_EQ)
        return max(0.6, min(1.6, 1 + w * (m / ml - 1)))

    def prob_jugador(self, jugador_id, liga, fecha, col, n, rival, es_local):
        hist = [r for r in self.por_jugador.get(jugador_id, []) if r["fecha"] < fecha]
        if not hist:
            return None, {}
        g = grupo_pos(hist[-1]["posicion"])
        pr = self.prior.get((liga, g, col)) or self.prior.get(("*", g, col), 0)
        tot = sum(valor_j(r, col) for r in hist)
        mins = sum(r["_min"] for r in hist)
        tasa = (tot + pr * PESO_PRIOR_MIN / 90) / (mins + PESO_PRIOR_MIN) * 90
        ult = hist[-5:]
        min_esp = 0.5 * sum(r["_min"] for r in ult) / len(ult) + 0.5 * mins / len(hist)
        fr = self.factor_rival(liga, rival, fecha, col, not es_local)
        mu = tasa / 90 * min_esp * fr
        if col == "tarjeta":
            p = 1 - pow(2.718281828, -mu)
        else:
            p = nb_cola(mu, K[col], n)
        return p, {"tasa90": round(tasa, 3), "min_esp": round(min_esp, 1), "f_rival": round(fr, 3),
                   "mu": round(mu, 3), "partidos_hist": len(hist)}

    # ------------------------------------------------------------ modelo equipo
    def mu_equipo(self, liga, equipo, rival, fecha, est, es_local):
        cf = "tarjetas_f" if est == "tarjetas" else f"{est}_f"
        cc = "tarjetas_c" if est == "tarjetas" else f"{est}_c"
        a, na = self.media_equipo(liga, equipo, fecha, cf, 1 if es_local else 0)
        d, nd = self.media_equipo(liga, rival, fecha, cc, 0 if es_local else 1)
        ml = self.media_liga.get((liga, 1 if es_local else 0), {}).get(est) or \
            self.media_liga.get(("*", 1 if es_local else 0), {}).get(est)
        if ml is None:
            return None
        a = (a * na + ml * PESO_PRIOR_EQ) / (na + PESO_PRIOR_EQ) if a is not None else ml
        d = (d * nd + ml * PESO_PRIOR_EQ) / (nd + PESO_PRIOR_EQ) if d is not None else ml
        return a * d / ml if ml else None


def prob_ou(mu, k, linea, lado):
    n = int(linea + 0.5)  # Más 9.5 -> X >= 10
    p_mas = nb_cola(mu, k, n)
    return p_mas if lado == "Más" else 1 - p_mas


def main():
    base = Base()
    if not base.eq:
        sys.exit("No hay datos de ESPN")
    # Último snapshot de cada partido antes del inicio
    partidos = {}
    for fn in sorted(glob.glob(os.path.join(ROOT, "data", "2026-*", "*futbol_completo.json"))):
        for p in json.load(open(fn)).get("partidos", []):
            if p.get("isLive") or LIGAS_EXCLUIR.search(p.get("leagueName") or "") or \
               LIGAS_EXCLUIR.search(p.get("name") or ""):
                continue
            partidos[p["eventId"]] = p  # el archivo más nuevo pisa al anterior
    filas, sin_espn = [], []
    for p in partidos.values():
        loc, vis = p.get("homeTeam"), p.get("awayTeam")
        r_loc = base.buscar_partido(loc, vis, p["startTime"])
        if not r_loc:
            sin_espn.append(f'{p["startTime"][:10]} {p.get("leagueName")}: {p.get("name")}')
            continue
        pid, liga, fecha = r_loc["partido_id"], r_loc["liga"], r_loc["fecha"]
        r_vis = next((r for r in base.eq if r["partido_id"] == pid and r["local"] == "0"), None)
        jugadores = base.por_partido_j.get(pid, [])
        eq_nombre = {"local": r_loc["equipo"], "visita": r_loc["rival"]}
        for s in leer_props(p):
            fila = {"fecha": fecha, "liga": liga, "partido": f"{loc} - {vis}", "mercado": s["mercado"],
                    "lado": s["lado"], "linea": s["linea"], "cuota": s["cuota"],
                    "implicita": round(1 / s["cuota"], 4)}
            if s["clase"] == "jugador":
                cand = sorted(((sim_jugador(s["jugador"], r["jugador"]), r) for r in jugadores),
                              key=lambda x: -x[0])
                fila["jugador"] = s["jugador"]
                if not cand or cand[0][0] < 1.6:
                    fila["resultado"] = "nulo"  # no jugó (o no se encontró): Betano anula
                    filas.append(fila)
                    continue
                r = cand[0][1]
                real = valor_j(r, s["col"])
                fila["real"] = real
                fila["resultado"] = int(real >= s["n"])
                es_local = r["local"] == "1"
                rival = r["rival"]
                p_mod, info = base.prob_jugador(r["jugador_id"], liga, fecha, s["col"], s["n"], rival, es_local)
                fila["prob_modelo"] = round(p_mod, 4) if p_mod is not None else ""
                fila.update(info)
                fila["titular"] = r["titular"]
                ult = s.get("ult5") or []
                if ult and s["col"] != "tarjeta":
                    fila["frec_ult5"] = round(sum(1 for x in ult if x >= s["n"]) / len(ult), 2)
            else:
                est, quien = s["col"], s["quien"]
                rr = {"local": r_loc, "visita": r_vis}
                if quien == "total":
                    real = sum((x[f"{est}_f"] if est == "tarjetas" else f(x[f"{est}_f"]) or 0) for x in (r_loc, r_vis) if x)
                elif rr.get(quien):
                    x = rr[quien]
                    real = x["tarjetas_f"] if est == "tarjetas" else f(x[f"{est}_f"])
                else:
                    real = None
                if real is None:
                    fila["resultado"] = "nulo"
                    filas.append(fila)
                    continue
                fila["real"] = real
                gana = real > s["linea"] if s["lado"] == "Más" else real < s["linea"]
                fila["resultado"] = int(gana) if real != s["linea"] else "nulo"
                fila["prob_sin_margen"] = round(prob_sin_margen(s["cuota"], s.get("cuota_otro")) or 0, 4) or ""
                mus = []
                for q in (["local", "visita"] if quien == "total" else [quien]):
                    eqn = eq_nombre[q]
                    riv = eq_nombre["visita" if q == "local" else "local"]
                    mus.append(base.mu_equipo(liga, eqn, riv, fecha, est, q == "local"))
                if all(m is not None for m in mus):
                    mu = sum(mus)
                    fila["mu"] = round(mu, 3)
                    fila["prob_modelo"] = round(prob_ou(mu, K[est], s["linea"], s["lado"]), 4)
            filas.append(fila)
    for fila in filas:  # probabilidad final con los mismos pesos que el motor
        pm = fila.get("prob_modelo")
        if pm in ("", None):
            continue
        if fila.get("jugador"):
            fila["prob_final"] = round(0.8 * pm + 0.2 * 0.7 * fila["implicita"], 4)
        elif fila.get("prob_sin_margen"):
            fila["prob_final"] = round(0.4 * pm + 0.6 * fila["prob_sin_margen"], 4)
    os.makedirs(OUT, exist_ok=True)
    cols = ["fecha", "liga", "partido", "mercado", "jugador", "lado", "linea", "cuota", "implicita",
            "prob_sin_margen", "prob_modelo", "prob_final", "resultado", "real", "frec_ult5", "titular", "tasa90", "min_esp",
            "f_rival", "mu", "partidos_hist"]
    with open(os.path.join(OUT, "filas.csv"), "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=cols, extrasaction="ignore")
        w.writeheader()
        w.writerows(filas)
    resumen = resumir(filas)
    resumen["partidos_betano"] = len(partidos)
    resumen["partidos_sin_espn"] = sin_espn
    with open(os.path.join(OUT, "resumen.json"), "w", encoding="utf-8") as fh:
        json.dump(resumen, fh, ensure_ascii=False, indent=1)
    print(json.dumps({k: v for k, v in resumen.items() if k != "partidos_sin_espn"}, ensure_ascii=False)[:3000])


def bloque(fs):
    v = [x for x in fs if x.get("resultado") in (0, 1)]
    if not v:
        return {"n": 0}
    g = sum(x["resultado"] for x in v)
    u = sum((x["cuota"] - 1) if x["resultado"] else -1 for x in v)
    imp = sum(x["implicita"] for x in v) / len(v)
    out = {"n": len(v), "aciertos": g, "pct": round(g / len(v), 3), "implicita_media": round(imp, 3),
           "u": round(u, 2), "roi": round(u / len(v), 3)}
    m = [x for x in v if x.get("prob_modelo") not in ("", None)]
    if m:
        out["modelo_medio"] = round(sum(x["prob_modelo"] for x in m) / len(m), 3)
        out["brier_modelo"] = round(sum((x["prob_modelo"] - x["resultado"]) ** 2 for x in m) / len(m), 4)
        out["brier_betano"] = round(sum((x["implicita"] - x["resultado"]) ** 2 for x in m) / len(m), 4)
    return out


def resumir(filas):
    r = {"total": bloque(filas), "por_mercado": {}, "por_tramo_cuota": {}, "por_puntos_modelo": {},
         "por_mercado_puntos_4mas": {}, "frec_ult5": {}}
    grp = defaultdict(list)
    for x in filas:
        grp[f'{x["mercado"]} | {x["lado"]}'].append(x)
    r["por_mercado"] = {k: bloque(v) for k, v in sorted(grp.items())}
    tramos = [(1, 1.2), (1.2, 1.4), (1.4, 1.7), (1.7, 2.1), (2.1, 3), (3, 5), (5, 1000)]
    for a, b in tramos:
        r["por_tramo_cuota"][f"{a}-{b}"] = bloque([x for x in filas if a <= x["cuota"] < b])
    for a, b in [(-100, -6), (-6, -3), (-3, 0), (0, 3), (3, 6), (6, 10), (10, 100)]:
        sel = [x for x in filas if x.get("prob_modelo") not in ("", None) and a <= (x["prob_modelo"] - x["implicita"]) * 100 < b]
        r["por_puntos_modelo"][f"{a} a {b}"] = bloque(sel)
    for k, v in grp.items():
        sel = [x for x in v if x.get("prob_modelo") not in ("", None) and (x["prob_modelo"] - x["implicita"]) * 100 >= 4]
        r["por_mercado_puntos_4mas"][k] = bloque(sel)
    for clase in ("jugador", "equipo"):
        xs = [x for x in filas if bool(x.get("jugador")) == (clase == "jugador") and x.get("prob_final")
              and 1.15 <= x["cuota"] <= 4]
        r[f"puntos_final_{clase}"] = {}
        for a, b in [(-100, -5), (-5, 0), (0, 2), (2, 4), (4, 6), (6, 8), (8, 100)]:
            r[f"puntos_final_{clase}"][f"{a} a {b}"] = bloque(
                [x for x in xs if a <= (x["prob_final"] - x["implicita"]) * 100 < b])
        cal = {}
        for a in [i / 10 for i in range(10)]:
            sel = [x for x in xs if a <= x["prob_final"] < a + 0.1]
            if sel:
                cal[f"{a:.1f}"] = {"n": len(sel), "prob": round(sum(x["prob_final"] for x in sel) / len(sel), 3),
                                   "real": round(sum(x["resultado"] for x in sel if x["resultado"] in (0, 1)) /
                                                 max(1, sum(1 for x in sel if x["resultado"] in (0, 1))), 3)}
        r[f"calibracion_{clase}"] = cal
    for a, b in [(0, 0.2), (0.2, 0.6), (0.6, 0.8), (0.8, 1.01)]:
        r["frec_ult5"][f"{a}-{b}"] = bloque([x for x in filas if x.get("frec_ult5") not in ("", None) and a <= x["frec_ult5"] < b])
    return r


if __name__ == "__main__":
    main()
