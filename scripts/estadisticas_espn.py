# Actualizacion manual 07-12 01:05
"""Base de datos de la temporada NBA desde ESPN: una fila por jugador y partido.

Recorre día por día desde INICIO hasta hoy, baja el detalle (boxscore) de cada partido
terminado que no esté guardado y lo agrega a data/estadisticas/jugadores_partidos.csv.
La primera vez baja toda la temporada; después solo los partidos nuevos.
"""
import csv
import json
import os
import time
import urllib.request
from datetime import date, datetime, timedelta, timezone

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DIR = os.path.join(ROOT, "data", "estadisticas")
CSV = os.path.join(DIR, "jugadores_partidos.csv")
HECHOS = os.path.join(DIR, "partidos_guardados.json")
INICIO = date.fromisoformat(os.environ.get("INICIO") or "2026-10-01")
CHILE = timezone(timedelta(hours=-3))
UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) Chrome/131.0"
SB = "https://site.api.espn.com/apis/site/v2/sports/basketball/nba"
COLS = ["fecha", "partido_id", "equipo", "rival", "local", "jugador_id", "jugador", "titular",
        "no_jugo", "min", "pts", "reb", "ast", "triples", "rob", "tap", "perd", "pra"]


def get(url):
    for intento in range(3):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": UA})
            with urllib.request.urlopen(req, timeout=30) as r:
                return json.loads(r.read())
        except Exception:  # noqa: BLE001
            time.sleep(2 + intento * 3)
    return None


def num(v):
    try:
        return float(str(v).split("-")[0])
    except ValueError:
        return None


def filas_partido(fecha, ev_id, summ):
    filas = []
    equipos = summ["boxscore"]["players"]
    comp = summ["header"]["competitions"][0]["competitors"]
    local = {c["team"]["abbreviation"]: c["homeAway"] == "home" for c in comp}
    abrevs = [t["team"]["abbreviation"] for t in equipos]
    for t in equipos:
        eq = t["team"]["abbreviation"]
        rival = [a for a in abrevs if a != eq][0]
        st = t["statistics"][0]
        nombres = [n.upper() for n in st["names"]]
        idx = {n: i for i, n in enumerate(nombres)}
        for a in st["athletes"]:
            s = a.get("stats") or []
            g = lambda k: num(s[idx[k]]) if (k in idx and len(s) > idx[k]) else None  # noqa: E731
            pts, reb, ast = g("PTS"), g("REB"), g("AST")
            filas.append({
                "fecha": fecha, "partido_id": ev_id, "equipo": eq, "rival": rival,
                "local": int(local.get(eq, False)), "jugador_id": a["athlete"]["id"],
                "jugador": a["athlete"]["displayName"], "titular": int(bool(a.get("starter"))),
                "no_jugo": int(bool(a.get("didNotPlay")) or not s), "min": g("MIN"),
                "pts": pts, "reb": reb, "ast": ast, "triples": g("3PT"), "rob": g("STL"),
                "tap": g("BLK"), "perd": g("TO"),
                "pra": (pts + reb + ast) if None not in (pts, reb, ast) else None,
            })
    return filas


os.makedirs(DIR, exist_ok=True)
hechos = set(json.load(open(HECHOS))) if os.path.exists(HECHOS) else set()
nuevo_csv = not os.path.exists(CSV)
agregados, filas_total = 0, 0
hoy = datetime.now(CHILE).date()
with open(CSV, "a", newline="", encoding="utf-8") as f:
    w = csv.DictWriter(f, fieldnames=COLS)
    if nuevo_csv:
        w.writeheader()
    d = INICIO
    while d <= hoy:
        sb = get(f"{SB}/scoreboard?dates={d.strftime('%Y%m%d')}")
        for ev in (sb or {}).get("events", []):
            if ev["id"] in hechos or not ev["status"]["type"].get("completed"):
                continue
            if ev.get("season", {}).get("type") not in (2, 3):  # solo temporada regular y playoffs
                continue
            summ = get(f"{SB}/summary?event={ev['id']}")
            if not summ or not summ.get("boxscore", {}).get("players"):
                continue
            filas = filas_partido(d.isoformat(), ev["id"], summ)
            w.writerows(filas)
            hechos.add(ev["id"])
            agregados += 1
            filas_total += len(filas)
        d += timedelta(days=1)

with open(HECHOS, "w") as f:
    json.dump(sorted(hechos), f)
print(f"Partidos nuevos: {agregados} · filas nuevas: {filas_total} · total partidos: {len(hechos)}")
