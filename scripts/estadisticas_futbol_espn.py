"""Base de datos de fútbol desde ESPN: una fila por jugador y partido, y una por equipo y partido.

Recorre día por día desde INICIO hasta ayer, en las ligas de LIGAS, baja el resumen de cada partido
terminado que no esté guardado y lo agrega a:
  data/estadisticas_futbol/jugadores_partidos.csv
  data/estadisticas_futbol/equipos_partidos.csv
Es incremental: la primera vez baja la temporada; después solo lo nuevo. Se detiene a los
MAX_MIN minutos y deja guardado lo hecho (correr de nuevo para seguir).
"""
import csv
import json
import os
import re
import time
import urllib.request
from datetime import date, datetime, timedelta, timezone

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DIR = os.path.join(ROOT, "data", "estadisticas_futbol")
CSV_J = os.path.join(DIR, "jugadores_partidos.csv")
CSV_E = os.path.join(DIR, "equipos_partidos.csv")
HECHOS = os.path.join(DIR, "partidos_guardados.json")
DIAS = os.path.join(DIR, "dias_revisados.json")
INICIO = date.fromisoformat(os.environ.get("INICIO") or "2026-07-15")
MAX_MIN = float(os.environ.get("MAX_MIN") or 50)
UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) Chrome/131.0"
BASE = "https://site.api.espn.com/apis/site/v2/sports/soccer"
LIGAS = (os.environ.get("LIGAS") or
         "eng.1,esp.1,ita.1,ger.1,fra.1,por.1,ned.1,tur.1,sco.1,eng.2,uefa.champions,uefa.europa,"
         "uefa.europa.conf,chi.1,arg.1,mex.1,par.1,bra.1,usa.1,conmebol.libertadores,"
         "conmebol.sudamericana,esp.copa_del_rey,ita.coppa_italia,ger.dfb_pokal,eng.fa,eng.league_cup").split(",")

COLS_J = ["fecha", "liga", "partido_id", "equipo", "rival", "local", "jugador_id", "jugador", "posicion",
          "titular", "entro", "min_entrada", "min_salida", "remates", "al_arco", "faltas_com", "faltas_rec",
          "amarillas", "rojas", "atajadas", "goles", "asist", "offsides"]
COLS_E = ["fecha", "liga", "partido_id", "equipo", "rival", "local", "goles_f", "goles_c", "corners_f",
          "corners_c", "remates_f", "remates_c", "al_arco_f", "al_arco_c", "faltas_f", "faltas_c",
          "amarillas_f", "amarillas_c", "rojas_f", "rojas_c", "posesion_f"]
MAPA_J = {"totalShots": "remates", "shotsOnTarget": "al_arco", "foulsCommitted": "faltas_com",
          "foulsSuffered": "faltas_rec", "yellowCards": "amarillas", "redCards": "rojas", "saves": "atajadas",
          "totalGoals": "goles", "goalAssists": "asist", "offsides": "offsides"}
MAPA_E = {"wonCorners": "corners", "totalShots": "remates", "shotsOnTarget": "al_arco",
          "foulsCommitted": "faltas", "yellowCards": "amarillas", "redCards": "rojas"}


def get(url):
    for i in range(3):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": UA})
            with urllib.request.urlopen(req, timeout=30) as r:
                return json.loads(r.read())
        except Exception:  # noqa: BLE001
            time.sleep(2 + 3 * i)
    return None


def num(v):
    try:
        return float(str(v).replace("%", "").split("-")[0])
    except (TypeError, ValueError):
        return ""


def minuto(clock):
    m = re.match(r"(\d+)'?(?:\+(\d+))?", str(clock or "").strip())
    return int(m.group(1)) + (int(m.group(2)) if m.group(2) else 0) if m else ""


def cargar_json(p, defecto):
    try:
        with open(p) as f:
            return json.load(f)
    except Exception:  # noqa: BLE001
        return defecto


def procesar(liga, ev, s):
    fecha = (ev.get("date") or "")[:10]
    comp = (ev.get("competitions") or [{}])[0]
    eqs = {}
    for c in comp.get("competitors", []) or []:
        eqs[str(c.get("id"))] = {"nombre": (c.get("team") or {}).get("displayName"),
                                 "local": c.get("homeAway") == "home", "goles": num(c.get("score"))}
    ids = list(eqs)
    if len(ids) != 2:
        return [], []
    rival = {ids[0]: ids[1], ids[1]: ids[0]}
    # Entradas y salidas desde keyEvents (participants: [entra, sale])
    entra, sale = {}, {}
    for k in s.get("keyEvents", []) or []:
        if "substitution" in str((k.get("type") or {}).get("type", "")).lower() or \
           "substitution" in str((k.get("type") or {}).get("text", "")).lower():
            parts = [str((p.get("athlete") or {}).get("id")) for p in k.get("participants", []) or []]
            m = minuto((k.get("clock") or {}).get("displayValue"))
            if len(parts) >= 1:
                entra[parts[0]] = m
            if len(parts) >= 2:
                sale[parts[1]] = m
    # Equipos
    est = {}
    for t in (s.get("boxscore") or {}).get("teams", []) or []:
        tid = str((t.get("team") or {}).get("id"))
        est[tid] = {st.get("name"): st.get("displayValue") for st in t.get("statistics", []) or []}
    filas_e = []
    for tid in ids:
        a, b = est.get(tid, {}), est.get(rival[tid], {})
        f = {"fecha": fecha, "liga": liga, "partido_id": ev["id"], "equipo": eqs[tid]["nombre"],
             "rival": eqs[rival[tid]]["nombre"], "local": int(eqs[tid]["local"]),
             "goles_f": eqs[tid]["goles"], "goles_c": eqs[rival[tid]]["goles"],
             "posesion_f": num(a.get("possessionPct"))}
        for k, v in MAPA_E.items():
            f[f"{v}_f"], f[f"{v}_c"] = num(a.get(k)), num(b.get(k))
        filas_e.append(f)
    # Jugadores
    filas_j = []
    for r in s.get("rosters", []) or []:
        tid = str((r.get("team") or {}).get("id"))
        if tid not in eqs:
            continue
        for p in r.get("roster", []) or []:
            stats = {st.get("name"): st.get("value", st.get("displayValue")) for st in p.get("stats", []) or []}
            if not stats or not num(stats.get("appearances")):
                continue
            aid = str((p.get("athlete") or {}).get("id"))
            f = {"fecha": fecha, "liga": liga, "partido_id": ev["id"], "equipo": eqs[tid]["nombre"],
                 "rival": eqs[rival[tid]]["nombre"], "local": int(eqs[tid]["local"]), "jugador_id": aid,
                 "jugador": (p.get("athlete") or {}).get("displayName"),
                 "posicion": (p.get("position") or {}).get("abbreviation"),
                 "titular": int(bool(p.get("starter"))), "entro": int(bool(num(stats.get("subIns")))),
                 "min_entrada": 0 if p.get("starter") else entra.get(aid, ""), "min_salida": sale.get(aid, "")}
            for k, v in MAPA_J.items():
                f[v] = num(stats.get(k))
            filas_j.append(f)
    return filas_j, filas_e


def agregar(path, cols, filas):
    nuevo = not os.path.exists(path)
    with open(path, "a", newline="") as f:
        w = csv.DictWriter(f, fieldnames=cols)
        if nuevo:
            w.writeheader()
        w.writerows(filas)


def main():
    os.makedirs(DIR, exist_ok=True)
    hechos = set(cargar_json(HECHOS, []))
    dias = cargar_json(DIAS, {})
    t0 = time.time()
    ayer = (datetime.now(timezone(timedelta(hours=-3))) - timedelta(days=1)).date()
    nuevos = 0
    try:
        for liga in [l.strip() for l in LIGAS if l.strip()]:
            d = INICIO
            while d <= ayer:
                clave = f"{liga}|{d.isoformat()}"
                # Los días de más de 3 días atrás ya revisados no se repiten
                if clave in dias and (ayer - d).days > 3:
                    d += timedelta(days=1)
                    continue
                if (time.time() - t0) / 60 > MAX_MIN:
                    raise TimeoutError
                sb = get(f"{BASE}/{liga}/scoreboard?dates={d.strftime('%Y%m%d')}")
                for ev in (sb or {}).get("events", []) or []:
                    if ev["id"] in hechos or not (ev.get("status") or {}).get("type", {}).get("completed"):
                        continue
                    s = get(f"{BASE}/{liga}/summary?event={ev['id']}")
                    if not s:
                        continue
                    fj, fe = procesar(liga, ev, s)
                    agregar(CSV_J, COLS_J, fj)
                    agregar(CSV_E, COLS_E, fe)
                    hechos.add(ev["id"])
                    nuevos += 1
                if sb is not None:
                    dias[clave] = 1
                d += timedelta(days=1)
    except TimeoutError:
        print("Tiempo máximo alcanzado: correr de nuevo para seguir")
    with open(HECHOS, "w") as f:
        json.dump(sorted(hechos), f)
    with open(DIAS, "w") as f:
        json.dump(dias, f)
    print(f"Partidos nuevos: {nuevos}; total: {len(hechos)}")


if __name__ == "__main__":
    main()
