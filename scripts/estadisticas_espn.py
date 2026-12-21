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
# Desde el 21/12/2026: tiros y faltas en un archivo APARTE (jugadores_partidos.csv no cambia: lo leen el motor,
# el registro y el backtest). Mismo partido_id y jugador_id. Los partidos nuevos salen de la misma descarga; los
# anteriores se rellenan una vez (consultas gratuitas a ESPN; RELLENAR_TIROS=0 lo apaga, RELLENO_MAX lo limita).
TIROS_CSV = os.path.join(DIR, "jugadores_partidos_tiros.csv")
TIROS_HECHOS = os.path.join(DIR, "tiros_guardados.json")
TIROS_COLS = ["fecha", "partido_id", "equipo", "jugador_id", "jugador", "no_jugo",
              "fgm", "fga", "tpm", "tpa", "ftm", "fta", "pf"]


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


def par(v):
    """'5-12' -> (5.0, 12.0) (anotados, intentados). Cualquier otra cosa -> (None, None)."""
    try:
        a, b = str(v).split("-")
        return float(a), float(b)
    except (ValueError, TypeError):
        return None, None


def filas_tiros(fecha, ev_id, summ):
    filas = []
    for t in summ["boxscore"]["players"]:
        eq = t["team"]["abbreviation"]
        st = t["statistics"][0]
        idx = {n.upper(): i for i, n in enumerate(st["names"])}

        def campo(s, *claves):
            for k in claves:
                if k in idx and len(s) > idx[k]:
                    return s[idx[k]]
            return None
        for a in st["athletes"]:
            s = a.get("stats") or []
            fgm, fga = par(campo(s, "FG", "FGM-A"))
            tpm, tpa = par(campo(s, "3PT", "3PM-A"))
            ftm, fta = par(campo(s, "FT", "FTM-A"))
            filas.append({"fecha": fecha, "partido_id": ev_id, "equipo": eq, "jugador_id": a["athlete"]["id"],
                          "jugador": a["athlete"]["displayName"], "no_jugo": int(bool(a.get("didNotPlay")) or not s),
                          "fgm": fgm, "fga": fga, "tpm": tpm, "tpa": tpa, "ftm": ftm, "fta": fta,
                          "pf": num(campo(s, "PF")) if campo(s, "PF") not in (None, "") else None})
    return filas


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
tiros_hechos = set(json.load(open(TIROS_HECHOS))) if os.path.exists(TIROS_HECHOS) else set()


def _ids_en(ruta):
    if not os.path.exists(ruta):
        return set()
    with open(ruta, encoding="utf-8") as fr:
        return {r["partido_id"] for r in csv.DictReader(fr)}


# Idempotente ante reintentos (desde el 21/12/2026): un partido que ya tiene filas en el CSV cuenta como guardado,
# aunque la corrida anterior se haya cortado antes de actualizar el JSON de control. Así nunca se duplican filas.
hechos |= _ids_en(CSV)
tiros_hechos |= _ids_en(TIROS_CSV)
nuevo_csv = not os.path.exists(CSV)
nuevo_tiros = not os.path.exists(TIROS_CSV)
agregados, filas_total, tiros_nuevos = 0, 0, 0
hoy = datetime.now(CHILE).date()
with open(CSV, "a", newline="", encoding="utf-8") as f, open(TIROS_CSV, "a", newline="", encoding="utf-8") as ft:
    w = csv.DictWriter(f, fieldnames=COLS)
    wt = csv.DictWriter(ft, fieldnames=TIROS_COLS)
    if nuevo_csv:
        w.writeheader()
    if nuevo_tiros:
        wt.writeheader()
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
            if ev["id"] not in tiros_hechos:  # misma descarga: sin consultas extra
                wt.writerows(filas_tiros(d.isoformat(), ev["id"], summ))
                tiros_hechos.add(ev["id"])
                tiros_nuevos += 1
            agregados += 1
            filas_total += len(filas)
        d += timedelta(days=1)

    # Relleno único de tiros para partidos ya guardados antes del 21/12/2026 (ESPN, gratis).
    pendientes = sorted(hechos - tiros_hechos)
    if pendientes and (os.environ.get("RELLENAR_TIROS") or "1") != "0":
        fechas = {}
        with open(CSV, encoding="utf-8") as fr:
            for r in csv.DictReader(fr):
                fechas.setdefault(r["partido_id"], r["fecha"])
        for ev_id in pendientes[: int(os.environ.get("RELLENO_MAX") or 600)]:
            summ = get(f"{SB}/summary?event={ev_id}")
            if summ is None:
                continue  # error temporal: se reintenta en la próxima corrida
            if summ.get("boxscore", {}).get("players"):
                wt.writerows(filas_tiros(fechas.get(ev_id, ""), ev_id, summ))
            tiros_hechos.add(ev_id)
            tiros_nuevos += 1

with open(HECHOS, "w") as f:
    json.dump(sorted(hechos), f)
with open(TIROS_HECHOS, "w") as f:
    json.dump(sorted(tiros_hechos), f)
print(f"Partidos nuevos: {agregados} · filas nuevas: {filas_total} · total partidos: {len(hechos)} · "
      f"tiros: {tiros_nuevos} partidos agregados ({len(tiros_hechos)} de {len(hechos)})")
