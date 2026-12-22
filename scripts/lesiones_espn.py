"""Reporte de lesiones de los partidos de hoy y mañana (ESPN) -> data/lesiones/ultimo.json
(y desde el 21/12/2026 también data/lesiones/AAAA-MM-DD/HHMM.json, historial con hora de Chile)

Formato: {"generado": ..., "equipos": {"MIN": [{"jugador", "estado", "detalle"}], ...}}
Estados típicos de ESPN: Out, Day-To-Day, Questionable, Doubtful, Probable.
"""
import json
import os
import time
import urllib.request
from datetime import datetime, timedelta, timezone

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "data", "lesiones")
SB = "https://site.api.espn.com/apis/site/v2/sports/basketball/nba"
ET = timezone(timedelta(hours=-5))
CHILE = timezone(timedelta(hours=-3))


def get(url):
    for i in range(3):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
            with urllib.request.urlopen(req, timeout=30) as r:
                return json.loads(r.read())
        except Exception:  # noqa: BLE001
            time.sleep(2 + 3 * i)
    return None


equipos = {}
partidos = []
hoy = datetime.now(ET).date()
for d in (hoy, hoy + timedelta(days=1)):
    sb = get(f"{SB}/scoreboard?dates={d.strftime('%Y%m%d')}") or {}
    for ev in sb.get("events", []):
        if ev["status"]["type"].get("completed"):
            continue
        partidos.append(ev.get("shortName"))
        summ = get(f"{SB}/summary?event={ev['id']}") or {}
        for t in summ.get("injuries", []):
            abbr = (t.get("team") or {}).get("abbreviation")
            if not abbr:
                continue
            lista = equipos.setdefault(abbr, [])
            for inj in t.get("injuries", []):
                ath = inj.get("athlete") or {}
                det = inj.get("details") or {}
                lista.append({
                    "jugador": ath.get("displayName"),
                    "estado": inj.get("status") or (inj.get("type") or {}).get("description"),
                    "detalle": " ".join(str(x) for x in (det.get("type"), det.get("location"), det.get("detail")) if x),
                })

os.makedirs(OUT, exist_ok=True)
salida = {"generado": datetime.now(CHILE).isoformat(timespec="minutes"), "partidos": partidos, "equipos": equipos}
if not partidos and not equipos and os.environ.get("EXIGIR_DATOS") == "1":
    raise SystemExit("ESPN no devolvió partidos: no se guarda un reporte vacío")
if os.environ.get("SOLO_HISTORIAL") != "1":  # las fotos extra (22/12/2026) no pisan la que usa el motor
    with open(os.path.join(OUT, "ultimo.json"), "w", encoding="utf-8") as f:
        json.dump(salida, f, ensure_ascii=False, indent=1)
# Desde el 21/12/2026: historial (lo que se sabía a esa hora), además de ultimo.json. Hora de Chile.
from zoneinfo import ZoneInfo  # noqa: E402
ahora_cl = datetime.now(ZoneInfo("America/Santiago"))  # respeta el cambio de horario
carpeta = os.path.join(OUT, ahora_cl.strftime("%Y-%m-%d"))
os.makedirs(carpeta, exist_ok=True)
with open(os.path.join(carpeta, ahora_cl.strftime("%H%M") + ".json"), "w", encoding="utf-8") as f:
    json.dump(salida, f, ensure_ascii=False, indent=1)
print(f"Partidos: {len(partidos)} · equipos con reporte: {len(equipos)} · jugadores: {sum(len(v) for v in equipos.values())}")
