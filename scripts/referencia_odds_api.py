"""Cuotas de referencia (FanDuel, DraftKings, Pinnacle...) desde The Odds API.

Sirven para calcular el "precio justo" de cada prop quitando el margen de la casa.
La clave va como secreto de GitHub: ODDS_API_KEY (nunca en el código; el repo es público).

Variables:
  ODDS_API_KEY  clave (secreto)
  MERCADOS      por defecto player_points,player_rebounds,player_assists
  ALTERNAS      "1" agrega las líneas alternativas (duplica el gasto por partido)
  REGIONES      por defecto us (FanDuel, DraftKings...). Cada región y cada mercado gasta crédito.
  MAX_PARTIDOS  máximo de partidos a bajar (por defecto 8). Cada partido gasta (mercados x regiones) créditos.
  SOLO_BETANO   "1" (por defecto): baja solo los partidos que están en data/ultimo_nba.json de Betano.
"""
import json
import os
import sys
import urllib.request
import urllib.error
from datetime import datetime, timezone, timedelta

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CHILE = timezone(timedelta(hours=-3))
BASE = "https://api.the-odds-api.com/v4/sports/basketball_nba"
KEY = os.environ.get("ODDS_API_KEY", "").strip()
MERCADOS = os.environ.get("MERCADOS") or "player_points,player_rebounds,player_assists,player_threes,player_steals,player_blocks"
if (os.environ.get("ALTERNAS") or "0") == "1":
    # líneas alternativas (X+) de FanDuel/DraftKings: más créditos, mejor precio justo en cuotas bajas
    MERCADOS += ",player_points_alternate,player_rebounds_alternate,player_assists_alternate"
REGIONES = os.environ.get("REGIONES") or "us"
MAX = int(os.environ.get("MAX_PARTIDOS") or 8)
SOLO_BETANO = (os.environ.get("SOLO_BETANO") or "1") == "1"

if not KEY:
    print("Falta el secreto ODDS_API_KEY en GitHub.", file=sys.stderr)
    sys.exit(1)

credito = {}


def get(url):
    try:
        with urllib.request.urlopen(url, timeout=60) as r:
            credito["usados"] = r.headers.get("x-requests-used")
            credito["restantes"] = r.headers.get("x-requests-remaining")
            credito["ultimo_costo"] = r.headers.get("x-requests-last")
            return json.loads(r.read())
    except urllib.error.HTTPError as e:
        print(f"Error {e.code}: {e.read().decode('utf-8', 'replace')[:500]}", file=sys.stderr)
        sys.exit(1)


eventos = get(f"{BASE}/events?apiKey={KEY}")  # no gasta crédito
ahora = datetime.now(timezone.utc)
proximos = [e for e in eventos if datetime.fromisoformat(e["commence_time"].replace("Z", "+00:00")) > ahora]
if SOLO_BETANO:
    with open(os.path.join(ROOT, "data", "ultimo_nba.json"), encoding="utf-8") as f:
        equipos_betano = {t.lower() for ev in json.load(f).get("partidos", [])
                          for t in (ev.get("homeTeam"), ev.get("awayTeam")) if t}
    proximos = [e for e in proximos if e["home_team"].lower() in equipos_betano
                or e["away_team"].lower() in equipos_betano]
salida = {"descargado": datetime.now(CHILE).isoformat(), "mercados": MERCADOS,
          "regiones": REGIONES, "partidos": []}
for ev in proximos[:MAX]:
    url = (f"{BASE}/events/{ev['id']}/odds?apiKey={KEY}&regions={REGIONES}"
           f"&markets={MERCADOS}&oddsFormat=decimal")
    salida["partidos"].append(get(url))
salida["credito"] = credito
salida["partidos_disponibles"] = len(proximos)

hoy = datetime.now(CHILE)
carpeta = os.path.join(ROOT, "data", "referencia", hoy.strftime("%Y-%m-%d"))
os.makedirs(carpeta, exist_ok=True)
with open(os.path.join(carpeta, hoy.strftime("%H%M") + "_nba_props.json"), "w", encoding="utf-8") as f:
    json.dump(salida, f, ensure_ascii=False, indent=1)
with open(os.path.join(ROOT, "data", "referencia", "ultimo_nba_props.json"), "w", encoding="utf-8") as f:
    json.dump(salida, f, ensure_ascii=False, indent=1)

casas = sorted({b["key"] for p in salida["partidos"] for b in p.get("bookmakers", [])})
print(f"Partidos próximos: {len(proximos)} · descargados: {len(salida['partidos'])}")
print(f"Casas con props: {', '.join(casas) or 'ninguna'}")
print(f"Crédito: usados {credito.get('usados')} · restantes {credito.get('restantes')}")
