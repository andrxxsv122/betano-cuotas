"""Prueba qué fuente de estadísticas de jugadores NBA responde desde GitHub."""
import json
import os
import time
import urllib.request
from datetime import datetime, timezone, timedelta

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "data", "prueba_estadisticas")
os.makedirs(OUT, exist_ok=True)
UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0 Safari/537.36"
res = {"inicio": datetime.now(timezone(timedelta(hours=-3))).isoformat()}


def get(url, headers=None, timeout=30):
    h = {"User-Agent": UA, "Accept": "application/json"}
    h.update(headers or {})
    t = time.time()
    try:
        with urllib.request.urlopen(urllib.request.Request(url, headers=h), timeout=timeout) as r:
            body = r.read()
            return {"estado": r.status, "bytes": len(body), "seg": round(time.time() - t, 1)}, json.loads(body)
    except Exception as e:  # noqa: BLE001
        return {"error": repr(e)[:250], "seg": round(time.time() - t, 1)}, None


# 1) NBA oficial (cdn.nba.com)
info, sched = get("https://cdn.nba.com/static/json/staticData/scheduleLeagueV2.json")
res["nba_cdn_calendario"] = info
if sched:
    jugados = [g for d in sched["leagueSchedule"]["gameDates"] for g in d["games"] if g.get("gameStatus") == 3]
    res["nba_cdn_partidos_terminados"] = len(jugados)
    if jugados:
        gid = jugados[-1]["gameId"]
        info2, box = get(f"https://cdn.nba.com/static/json/liveData/boxscore/boxscore_{gid}.json")
        res["nba_cdn_boxscore"] = info2
        if box:
            p = box["game"]["homeTeam"]["players"][0]
            res["nba_cdn_ejemplo"] = {"partido": gid, "jugador": p.get("name"),
                                      "stats": {k: p["statistics"].get(k) for k in ("minutes", "points", "reboundsTotal", "assists")}}

# 2) stats.nba.com
info, data = get("https://stats.nba.com/stats/playergamelogs?Season=2026-27&SeasonType=Regular%20Season&LeagueID=00",
                 headers={"Referer": "https://www.nba.com/", "Origin": "https://www.nba.com",
                          "x-nba-stats-origin": "stats", "x-nba-stats-token": "true"}, timeout=25)
res["stats_nba"] = info
if data:
    res["stats_nba_filas"] = len(data["resultSets"][0]["rowSet"])

# 3) ESPN
info, sb = get("https://site.api.espn.com/apis/site/v2/sports/basketball/nba/scoreboard")
res["espn_marcador"] = info
if sb and sb.get("events"):
    ev = sb["events"][0]["id"]
    info2, summ = get(f"https://site.api.espn.com/apis/site/v2/sports/basketball/nba/summary?event={ev}")
    res["espn_resumen"] = info2
    if summ:
        res["espn_tiene_boxscore"] = bool(summ.get("boxscore", {}).get("players"))

with open(os.path.join(OUT, "resultado.json"), "w", encoding="utf-8") as f:
    json.dump(res, f, ensure_ascii=False, indent=1)
print(json.dumps(res, ensure_ascii=False, indent=1))
