"""Motor del Prop Lab Fútbol.

Lee data/ultimo_futbol.json (Betano, modo completo), la base de ESPN (data/estadisticas_futbol) y la
referencia de SGO (data/referencia_sgo/ultimo.json, si existe). Para cada selección calcula:
  - probabilidad del modelo propio (binomial negativa, tasa por 90', minutos esperados, rival, localía);
  - referencia (SGO sin margen con 2+ casas con los dos lados = real; un solo lado = precio estimado);
  - alarmas en tres niveles (bloqueo / baja un nivel / solo aviso) según los aprendizajes del proyecto;
  - categoría: Valor, Buena, Leve, Sin ventaja, Modelo (prueba), Bloqueada.
Salida: data/motor_futbol/ultimo.json (y copia con fecha).
"""
import json
import os
import sys
from collections import defaultdict
from datetime import datetime, timedelta, timezone

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from backtest_futbol import K, Base, grupo_pos, prob_ou, valor_j  # noqa: E402
from futbol_comun import (LIGAS_EXCLUIR, ROOT, leer_props, nb_cola, norm, prob_sin_margen,  # noqa: E402
                          sim_equipo, sim_jugador)

CHILE = timezone(timedelta(hours=-3))
OUT = os.path.join(ROOT, "data", "motor_futbol")
# Mapa nombre de liga Betano -> liga ESPN (para priors y medias de liga)
LIGA_ESPN = {"premier league": "eng.1", "laliga": "esp.1", "serie a": "ita.1", "bundesliga": "ger.1",
             "ligue 1": "fra.1", "primeira liga": "por.1", "eredivisie": "ned.1", "super lig": "tur.1",
             "premiership": "sco.1", "championship": "eng.2", "champions league": "uefa.champions",
             "europa league": "uefa.europa", "conference league": "uefa.europa.conf",
             "primera division": "chi.1", "liga profesional": "arg.1", "liga mx": "mex.1",
             "brasileirao - serie a": "bra.1", "mls": "usa.1", "copa libertadores": "conmebol.libertadores",
             "copa sudamericana": "conmebol.sudamericana", "copa del rey": "esp.copa_del_rey",
             "coppa italia": "ita.coppa_italia", "dfb-pokal": "ger.dfb_pokal", "fa cup": "eng.fa"}


def liga_espn(p, base, ids_local):
    """Liga ESPN: por nombre o, si no, la liga donde más jugó el local últimamente."""
    n = (p.get("leagueName") or "").strip().lower()
    if n in LIGA_ESPN and n != "primera division":
        return LIGA_ESPN[n]
    if n == "primera division" and (p.get("regionName") or "").lower() == "chile":
        return "chi.1"
    ligas = defaultdict(int)
    for (lg, eq), filas in base.por_equipo.items():
        if eq in ids_local:
            ligas[lg] += len(filas)
    return max(ligas, key=ligas.get) if ligas else "*"


def nombre_espn(base, nombre):
    mejor, ms = None, 0
    for (_, eq) in base.por_equipo:
        s = sim_equipo(nombre, eq)
        if s > ms:
            mejor, ms = eq, s
    return mejor if ms >= 1.8 else None


def jugadores_equipo(base, equipo, desde):
    """Jugadores que jugaron por el equipo en los últimos 60 días (id -> última fila)."""
    out = {}
    for jid, filas in base.por_jugador.items():
        ult = filas[-1]
        if ult["equipo"] == equipo and ult["fecha"] >= desde:
            out[jid] = ult
    return out


def categoria(puntos, alarma_baja, bloqueo, ref_real, solo_modelo):
    """Valor solo con referencia externa real; sin ella, 6+ = 'Modelo 6+ (prueba)'."""
    if bloqueo:
        return "Bloqueada"
    if puntos is None:
        return "Sin datos"
    if puntos >= 6 and not alarma_baja and ref_real:
        return "Valor"
    if puntos >= 6 and not alarma_baja:
        return "Modelo 6+ (prueba)"
    if puntos >= 2:
        return "Buena"
    if puntos >= 0:
        return "Leve"
    return "Sin ventaja"


def main():
    base = Base()
    bet = json.load(open(os.path.join(ROOT, "data", "ultimo_futbol.json"), encoding="utf-8"))
    ref_path = os.path.join(ROOT, "data", "referencia_sgo", "ultimo.json")
    ref = json.load(open(ref_path, encoding="utf-8")) if os.path.exists(ref_path) else {}
    ahora = datetime.now(CHILE)
    hoy = ahora.date().isoformat()
    desde = (ahora.date() - timedelta(days=60)).isoformat()
    props_out, partidos_out = [], []
    for p in bet.get("partidos", []):
        if LIGAS_EXCLUIR.search((p.get("leagueName") or "") + " " + (p.get("name") or "")):
            continue
        inicio = datetime.fromisoformat(p["startTime"].replace("Z", "+00:00"))
        empezado = p.get("isLive") or inicio <= datetime.now(timezone.utc)
        loc_e, vis_e = nombre_espn(base, p.get("homeTeam")), nombre_espn(base, p.get("awayTeam"))
        liga = liga_espn(p, base, {loc_e})
        sels = leer_props(p)
        # 1X2 para saber quién es favorito (guion del partido)
        mres = next((m for m in p.get("markets", []) if m.get("type") == "MRES"), None)
        fav, p_fav = None, 0
        if mres and len(mres["selections"]) == 3:
            ps = [1 / s["price"] for s in mres["selections"]]
            t = sum(ps)
            if ps[0] / t > p_fav:
                fav, p_fav = "local", ps[0] / t
            if ps[2] / t > p_fav:
                fav, p_fav = "visita", ps[2] / t
        plantel = {"local": jugadores_equipo(base, loc_e, desde) if loc_e else {},
                   "visita": jugadores_equipo(base, vis_e, desde) if vis_e else {}}
        ref_eq = (ref.get("equipo") or {}).get(p["eventId"], {})
        ref_j = (ref.get("jugador") or {}).get(p["eventId"], {})
        alarmas_partido = []
        if not loc_e or not vis_e:
            alarmas_partido.append("Equipo sin datos en ESPN")
        if empezado:
            alarmas_partido.append("Partido ya empezado")
        filas_partido = []
        for s in sels:
            fila = {"partido": p.get("name"), "evento": p["eventId"], "liga": p.get("leagueName"),
                    "inicio": p["startTime"], "mercado": s["mercado"], "lado": s["lado"], "linea": s["linea"],
                    "cuota": s["cuota"], "implicita": round(1 / s["cuota"], 4), "col": s["col"],
                    "quien": s.get("quien"), "n": s.get("n"), "local": p.get("homeTeam"), "visita": p.get("awayTeam")}
            bloqueo, baja, aviso = list(alarmas_partido), [], []
            p_mod, p_ref, ref_real, casas = None, None, False, []
            if s["clase"] == "jugador":
                fila["jugador"] = s["jugador"]
                cand = []
                for q in ("local", "visita"):
                    for jid, r in plantel[q].items():
                        cand.append((sim_jugador(s["jugador"], r["jugador"]), q, jid, r))
                cand.sort(key=lambda x: -x[0])
                if not cand or cand[0][0] < 1.6:
                    bloqueo.append("Jugador sin datos en ESPN (#64)")
                else:
                    _, q, jid, r = cand[0]
                    rival = vis_e if q == "local" else loc_e
                    p_mod, info = base.prob_jugador(jid, liga, hoy, s["col"], s["n"], rival, q == "local")
                    fila.update(info)
                    fila["equipo"] = r["equipo"]
                    hist = base.por_jugador[jid]
                    ult5 = hist[-5:]
                    tit = sum(int(x["titular"]) for x in ult5)
                    fila["titular_ult5"] = f"{tit}/{len(ult5)}"
                    fila["valores_ult5"] = [valor_j(x, s["col"]) for x in ult5]
                    pos = grupo_pos(hist[-1]["posicion"])
                    fila["posicion"] = pos
                    if len(hist) < 5:
                        baja.append(f"Muestra corta: {len(hist)} partidos (#55)")
                    if tit <= 2:
                        baja.append("Suplente habitual: titularidad no confirmada (#57)")
                    elif tit < len(ult5):
                        aviso.append("Titularidad no confirmada (alineación ~1 h antes)")
                    if s["col"] == "atajadas":
                        arq = [x for x in hist[-3:] if x["titular"] == "1"]
                        if len(arq) < 2:
                            bloqueo.append("Arquero titular no confirmado (#65)")
                    if s["col"] in ("faltas_com",) and pos == "D" and tit < len(ult5):
                        baja.append("Faltas de defensor sin titularidad segura (#24)")
                    if s["col"] == "tarjeta":
                        aviso.append("Árbitro sin verificar (ESPN no lo trae)")
                    dias = (ahora.date() - datetime.fromisoformat(hist[-1]["fecha"]).date()).days
                    if dias > 21:
                        baja.append(f"Sin jugar hace {dias} días (posible lesión)")
                    rj = ref_j.get(f"{norm(s['jugador'])}|{s['col']}|{s['n']}")
                    if not rj:  # probar por apellido
                        ap = norm(s["jugador"]).split()[-1:]
                        rj = next((v for k, v in ref_j.items() if k.split("|")[1:] == [s["col"], str(s["n"])]
                                   and ap and k.split("|")[0].split()[-1:] == ap), None)
                    if rj:
                        p_ref, casas = rj["p"], rj["casas"]
                        baja.append("Precio estimado: referencia de un solo lado")
                ult = s.get("ult5") or []
                if ult and s["col"] != "tarjeta":
                    fila["frec_ult5_betano"] = f'{sum(1 for x in ult if x >= s["n"])}/{len(ult)}'
            else:
                est, quien = s["col"], s["quien"]
                mus = []
                for q in (["local", "visita"] if quien == "total" else [quien]):
                    eqn = loc_e if q == "local" else vis_e
                    riv = vis_e if q == "local" else loc_e
                    mus.append(base.mu_equipo(liga, eqn, riv, hoy, est, q == "local") if eqn and riv else None)
                if all(m is not None for m in mus):
                    mu = sum(mus)
                    fila["mu"] = round(mu, 2)
                    p_mod = prob_ou(mu, K[est], s["linea"], s["lado"])
                fila["prob_betano_sin_margen"] = round(prob_sin_margen(s["cuota"], s.get("cuota_otro")) or 0, 4) or None
                r = ref_eq.get(f"{est}|{quien}|{float(s['linea'])}")
                if r and r["dos_lados"] >= 2:
                    p_ref = r["p_mas"] if s["lado"] == "Más" else 1 - r["p_mas"]
                    ref_real, casas = True, [f'{r["dos_lados"]} casas, dos lados']
                elif r:
                    p_ref = r["p_mas"] if s["lado"] == "Más" else 1 - r["p_mas"]
                    casas = [f'{r["dos_lados"]} casa con dos lados']
                    baja.append("Precio estimado: menos de 2 casas con los dos lados")
                # Reglas del guion
                if est == "corners" and s["lado"] == "Menos" and fav and p_fav >= 0.55 and quien in ("total", fav):
                    baja.append("Menos de córners con favorito claro vs rival que se encierra (#62)")
                if est == "tarjetas":
                    aviso.append("Árbitro sin verificar (ESPN no lo trae)")
                    if s["lado"] == "Más" and fav and p_fav >= 0.6 and s["linea"] <= 1.5:
                        baja.append("Tarjetas Más con favorito que maneja la pelota: piso bajo (#57)")
                if est == "goles" and s["lado"] == "Más" and s["cuota"] <= 1.20 and fila.get("mu") and quien == "total":
                    if fila["mu"] < 2.6:
                        baja.append(f"Goles Más corto con λ {fila['mu']} < 2.6 (#67)")
                if est == "corners" and fav and quien == fav and s["lado"] == "Más":
                    aviso.append("No combinar con 'favorito gana' en el mismo boleto (#68)")
            fila["prob_modelo"] = round(p_mod, 4) if p_mod is not None else None
            fila["puntos_modelo"] = round((p_mod - fila["implicita"]) * 100, 1) if p_mod is not None else None
            fila["prob_ref"] = round(p_ref, 4) if p_ref is not None else None
            fila["puntos_ref"] = round((p_ref - fila["implicita"]) * 100, 1) if p_ref is not None else None
            fila["ref_casas"] = casas
            fila["ref_real"] = ref_real
            # Probabilidad final (pesos ajustados con el backtest de 07/12, ~60 partidos):
            #   jugador: 0,8 modelo + 0,2 × (0,7 × implícita de Betano)  (Betano cobra caro estas props)
            #   equipo:  0,4 modelo + 0,6 × Betano sin margen
            p_fin = None
            if p_mod is not None:
                if s["clase"] == "jugador":
                    p_fin = 0.8 * p_mod + 0.2 * 0.7 * fila["implicita"]
                elif fila.get("prob_betano_sin_margen"):
                    p_fin = 0.4 * p_mod + 0.6 * fila["prob_betano_sin_margen"]
                else:
                    p_fin = p_mod
            if ref_real:
                puntos, solo_modelo = fila["puntos_ref"], False
            elif p_ref is not None and p_fin is not None:
                p_fin = (p_ref + p_fin) / 2
                puntos, solo_modelo = round((p_fin - fila["implicita"]) * 100, 1), False
            elif p_fin is not None:
                puntos, solo_modelo = round((p_fin - fila["implicita"]) * 100, 1), True
            else:
                puntos, solo_modelo = None, True
            fila["prob_final"] = round(p_ref if ref_real else p_fin, 4) if (ref_real or p_fin is not None) else None
            # Modelo muy lejos de Betano sin margen: sospechar del dato antes que de la casa (#58/#63)
            pbm = fila.get("prob_betano_sin_margen")
            if p_mod is not None and pbm and abs(p_mod - pbm) >= 0.15:
                baja.append(f"Modelo y Betano difieren {abs(p_mod - pbm) * 100:.0f} pts: revisar el dato (#58/#63)")
            if s["clase"] == "equipo" and s["lado"] == "Menos" and s["col"] in ("corners", "remates"):
                aviso.append("Backtest: los Menos de córners/remates perdieron (−12%, 66 partidos)")
            # Si el modelo contradice la referencia por 10+ puntos: alarma (#55c)
            if p_ref is not None and p_mod is not None and abs(p_ref - p_mod) >= 0.10:
                baja.append(f"Modelo y referencia difieren {abs(p_ref - p_mod) * 100:.0f} pts")
            fila["puntos"] = puntos
            fila["alarmas_bloqueo"], fila["alarmas"], fila["avisos"] = bloqueo, baja, aviso
            fila["categoria"] = categoria(puntos, bool(baja), bool(bloqueo), ref_real, solo_modelo)
            # Backtest 07/12: las props de jugador de Betano con 0–6 pts perdieron (−22% a −53% ROI).
            # Hasta que el registro diga otra cosa, no pasan de "Leve".
            if s["clase"] == "jugador" and fila["categoria"] in ("Buena", "Modelo 6+ (prueba)", "Valor"):
                fila["categoria"] = "Leve"
                fila["avisos"].append("Props de jugador con ventaja perdieron en el backtest (Betano las cobra caras): solo registro")
            filas_partido.append(fila)
        # #58/#63: muchas líneas del mismo mercado con 6+ pts a la vez = sospechar del dato
        por_merc = defaultdict(list)
        for x in filas_partido:
            por_merc[(x["mercado"], x["lado"])].append(x)
        for k, xs in por_merc.items():
            altos = [x for x in xs if (x["puntos"] or 0) >= 6]
            if len(xs) >= 6 and len(altos) / len(xs) >= 0.4:
                for x in altos:
                    x["alarmas"].append("Muchas líneas del mismo mercado con ventaja: revisar el dato (#58/#63)")
                    if x["categoria"] == "Valor":
                        x["categoria"] = "Buena"
        props_out.extend(filas_partido)
        partidos_out.append({"evento": p["eventId"], "partido": p.get("name"), "liga": p.get("leagueName"),
                             "inicio": p["startTime"], "liga_espn": liga, "local_espn": loc_e, "visita_espn": vis_e,
                             "favorito": fav, "p_favorito": round(p_fav, 3), "selecciones": len(filas_partido),
                             "con_referencia": bool(ref_eq or ref_j), "alarmas": alarmas_partido})
    salida = {"generado": ahora.isoformat(), "betano_generado": bet.get("generado"),
              "referencia_generado": ref.get("generado"), "partidos": partidos_out, "props": props_out}
    os.makedirs(OUT, exist_ok=True)
    for path in (os.path.join(OUT, "ultimo.json"), os.path.join(OUT, f"{ahora.strftime('%Y-%m-%d_%H%M')}.json")):
        with open(path, "w", encoding="utf-8") as f:
            json.dump(salida, f, ensure_ascii=False)
    cats = defaultdict(int)
    for x in props_out:
        cats[x["categoria"]] += 1
    print(f"{len(partidos_out)} partidos, {len(props_out)} selecciones: {dict(cats)}")


if __name__ == "__main__":
    main()
