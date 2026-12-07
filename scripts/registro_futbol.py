"""Registro de prueba del Prop Lab Fútbol (1 u fija por selección, sin plata).

  python scripts/registro_futbol.py registrar   # guarda las selecciones del motor antes de los partidos
  python scripts/registro_futbol.py liquidar    # liquida con ESPN (solo partidos terminados)

Archivos: data/registro_futbol/props.csv y resumen.json
"""
import csv
import json
import os
import sys
from collections import defaultdict
from datetime import datetime, timedelta, timezone

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from backtest_futbol import Base, valor_j  # noqa: E402
from futbol_comun import ROOT, f, sim_jugador  # noqa: E402

DIR = os.path.join(ROOT, "data", "registro_futbol")
CSV = os.path.join(DIR, "props.csv")
COLS = ["id", "registrado", "inicio", "liga", "partido", "local", "visita", "mercado", "col", "quien", "n",
        "jugador", "lado", "linea", "cuota", "implicita", "prob_modelo", "puntos_modelo", "prob_ref", "puntos_ref",
        "ref_real", "puntos", "categoria", "alarmas", "avisos", "resultado", "real", "u"]


def leer():
    if not os.path.exists(CSV):
        return []
    return list(csv.DictReader(open(CSV, encoding="utf-8")))


def escribir(filas):
    os.makedirs(DIR, exist_ok=True)
    with open(CSV, "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=COLS, extrasaction="ignore")
        w.writeheader()
        w.writerows(filas)


def registrar():
    m = json.load(open(os.path.join(ROOT, "data", "motor_futbol", "ultimo.json"), encoding="utf-8"))
    filas = leer()
    ids = {r["id"] for r in filas}
    ahora = datetime.now(timezone.utc)
    nuevas = 0
    for p in m["props"]:
        if p["alarmas_bloqueo"] and any("empezado" in a for a in p["alarmas_bloqueo"]):
            continue
        if datetime.fromisoformat(p["inicio"].replace("Z", "+00:00")) <= ahora:
            continue
        if not 1.10 <= float(p["cuota"]) <= 6.0:  # fuera de este rango solo ruido
            continue
        pid = f'{p["evento"]}|{p["mercado"]}|{p.get("jugador") or ""}|{p["lado"]}|{p["linea"]}'
        if pid in ids:
            continue
        fila = {k: ("" if p.get(k) is None else p.get(k)) for k in COLS}
        fila.update({"id": pid, "registrado": m["generado"],
                     "alarmas": " · ".join(p["alarmas_bloqueo"] + p["alarmas"]), "avisos": " · ".join(p["avisos"]),
                     "resultado": "", "real": "", "u": ""})
        filas.append(fila)
        ids.add(pid)
        nuevas += 1
    escribir(filas)
    print(f"Registradas {nuevas} selecciones nuevas (total {len(filas)})")
    resumen(filas)


def liquidar():
    filas = leer()
    pend = [r for r in filas if r["resultado"] == ""]
    if not pend:
        print("Nada pendiente")
        resumen(filas)
        return
    base = Base()
    limite = datetime.now(timezone.utc) - timedelta(hours=2, minutes=30)
    hechas = 0
    cache = {}
    for r in pend:
        if datetime.fromisoformat(r["inicio"].replace("Z", "+00:00")) > limite:
            continue
        clave = (r["local"], r["visita"], r["inicio"])
        if clave not in cache:
            cache[clave] = base.buscar_partido(r["local"], r["visita"], r["inicio"])
        loc = cache[clave]
        if not loc:
            continue  # ESPN todavía no lo tiene como terminado
        pid = loc["partido_id"]
        vis = next((x for x in base.eq if x["partido_id"] == pid and x["local"] == "0"), None)
        if r["jugador"]:
            cand = sorted(((sim_jugador(r["jugador"], x["jugador"]), x) for x in base.por_partido_j.get(pid, [])),
                          key=lambda t: -t[0])
            if not cand or cand[0][0] < 1.6:
                r["resultado"], r["u"] = "nulo", 0
            else:
                real = valor_j(cand[0][1], r["col"])
                r["real"] = real
                r["resultado"] = int(real >= int(float(r["n"])))
        else:
            est = r["col"]
            def v(x):
                return x["tarjetas_f"] if est == "tarjetas" else f(x[f"{est}_f"])
            if r["quien"] == "total":
                real = (v(loc) or 0) + (v(vis) or 0) if vis else None
            else:
                x = loc if r["quien"] == "local" else vis
                real = v(x) if x else None
            if real is None:
                continue
            r["real"] = real
            linea = float(r["linea"])
            if real == linea:
                r["resultado"] = "nulo"
            else:
                r["resultado"] = int(real > linea if r["lado"] == "Más" else real < linea)
        if r["resultado"] in (0, 1):
            r["u"] = round(float(r["cuota"]) - 1, 3) if r["resultado"] else -1
        hechas += 1
    escribir(filas)
    print(f"Liquidadas {hechas}")
    resumen(filas)


def resumen(filas):
    def bloque(xs):
        v = [x for x in xs if str(x["resultado"]) in ("0", "1")]
        if not v:
            return {"n": 0}
        g = sum(int(x["resultado"]) for x in v)
        u = sum(float(x["u"]) for x in v)
        return {"n": len(v), "aciertos": g, "pct": round(g / len(v), 3),
                "implicita": round(sum(float(x["implicita"]) for x in v) / len(v), 3),
                "u": round(u, 2), "roi": round(u / len(v), 3)}
    out = {"generado": datetime.now(timezone(timedelta(hours=-3))).isoformat(), "total": bloque(filas),
           "pendientes": sum(1 for x in filas if x["resultado"] == ""), "por_categoria": {}, "por_mercado": {},
           "por_puntos": {}}
    g = defaultdict(list)
    for x in filas:
        g[x["categoria"]].append(x)
    out["por_categoria"] = {k: bloque(v) for k, v in g.items()}
    g = defaultdict(list)
    for x in filas:
        g[f'{x["mercado"]} | {x["lado"]}'].append(x)
    out["por_mercado"] = {k: bloque(v) for k, v in sorted(g.items())}
    for a, b in [(-100, -3), (-3, 0), (0, 2), (2, 4), (4, 6), (6, 100)]:
        out["por_puntos"][f"{a} a {b}"] = bloque([x for x in filas if x["puntos"] not in ("", None)
                                                  and a <= float(x["puntos"]) < b])
    # Una por jugador con ventaja (la de más puntos), para no contar escaleras
    mejor = {}
    for x in filas:
        if x["jugador"] and x["puntos"] not in ("", None) and float(x["puntos"]) >= 2:
            k = (x["partido"], x["jugador"])
            if k not in mejor or float(x["puntos"]) > float(mejor[k]["puntos"]):
                mejor[k] = x
    out["una_por_jugador_2mas"] = bloque(list(mejor.values()))
    os.makedirs(DIR, exist_ok=True)
    with open(os.path.join(DIR, "resumen.json"), "w", encoding="utf-8") as fh:
        json.dump(out, fh, ensure_ascii=False, indent=1)


if __name__ == "__main__":
    {"registrar": registrar, "liquidar": liquidar}[sys.argv[1]]()
