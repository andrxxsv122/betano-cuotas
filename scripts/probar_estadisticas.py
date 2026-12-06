"""Diagnóstico: qué partidos devuelve ESPN por fecha (tipo de temporada y estado)."""
import json, os, urllib.request
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "data", "prueba_estadisticas"); os.makedirs(OUT, exist_ok=True)
res = {}
for d in ["20261202", "20261203", "20261204", "20261205"]:
    for extra in ["", "&limit=100"]:
        u = f"https://site.api.espn.com/apis/site/v2/sports/basketball/nba/scoreboard?dates={d}{extra}"
        with urllib.request.urlopen(urllib.request.Request(u, headers={"User-Agent": "Mozilla/5.0"}), timeout=30) as r:
            sb = json.loads(r.read())
        res[d + extra] = [(e["id"], e["shortName"], e.get("season", {}).get("type"), e.get("season", {}).get("slug"),
                           e["status"]["type"].get("completed")) for e in sb.get("events", [])]
json.dump(res, open(os.path.join(OUT, "diagnostico.json"), "w"), indent=1)
print(json.dumps(res, indent=1))
