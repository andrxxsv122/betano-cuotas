"""Cuotas de referencia (FanDuel, DraftKings, Pinnacle...) desde The Odds API.

Sirven para calcular el "precio justo" de cada prop quitando el margen de la casa.
La clave va como secreto de GitHub: ODDS_API_KEY (nunca en el código; el repo es público).

Variables:
  ODDS_API_KEY  clave (secreto)
  MERCADOS      por defecto player_points,player_rebounds,player_assists
  ALTERNAS      "1" agrega las líneas alternativas (duplica el gasto por partido)
  REGIONES      por defecto us (FanDuel, DraftKings...). Cada región y cada mercado gasta crédito.
  CASAS         (desde el 11/12/2026) lista de casas; reemplaza a REGIONES. Hasta 10 casas cuestan lo mismo
                que una región. Por defecto, las 7 de EE. UU. que traen props + Caesars + Pinnacle y LowVig
                (casas "sharp", que pesan más en el precio justo si publican la prop). CASAS=- usa REGIONES.
  CIERRE        "1": corrida de cierre (cerca del inicio). Baja solo los partidos que tienen props
                "Valor"/"Buena"/"Limpia" registradas hoy y sin las líneas alternativas (gasta poco crédito).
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
CASAS = os.environ.get("CASAS") or ("fanduel,draftkings,betmgm,betrivers,bovada,betonlineag,mybookieag,"
                                    "williamhill_us,pinnacle,lowvig")
CIERRE = (os.environ.get("CIERRE") or "0") == "1"
if CIERRE:
    MERCADOS = ",".join(m for m in MERCADOS.split(",") if not m.endswith("_alternate"))
MAX = int(os.environ.get("MAX_PARTIDOS") or 8)
SOLO_BETANO = (os.environ.get("SOLO_BETANO") or "1") == "1"

if not KEY:
    print("Falta el secreto ODDS_API_KEY en GitHub.", file=sys.stderr)
    sys.exit(1)

credito = {}


def get(url, salir=True):
    try:
        with urllib.request.urlopen(url, timeout=60) as r:
            credito["usados"] = r.headers.get("x-requests-used")
            credito["restantes"] = r.headers.get("x-requests-remaining")
            credito["ultimo_costo"] = r.headers.get("x-requests-last")
            return json.loads(r.read())
    except urllib.error.HTTPError as e:
        print(f"Error {e.code}: {e.read().decode('utf-8', 'replace')[:500]}", file=sys.stderr)
        if not salir:
            return None
        sys.exit(1)


eventos = get(f"{BASE}/events?apiKey={KEY}")  # no gasta crédito
ahora = datetime.now(timezone.utc)
proximos = [e for e in eventos if datetime.fromisoformat(e["commence_time"].replace("Z", "+00:00")) > ahora]
# desde el 21/12/2026: cuántos partidos NBA lista la API en 12 h, antes de filtrar por Betano (control de Betano vacío)
eventos_12h = sum(1 for e in proximos if datetime.fromisoformat(e["commence_time"].replace("Z", "+00:00")) <= ahora + timedelta(hours=12))
if SOLO_BETANO:
    with open(os.path.join(ROOT, "data", "ultimo_nba.json"), encoding="utf-8") as f:
        equipos_betano = {t.lower() for ev in json.load(f).get("partidos", [])
                          for t in (ev.get("homeTeam"), ev.get("awayTeam")) if t}
    proximos = [e for e in proximos if e["home_team"].lower() in equipos_betano
                or e["away_team"].lower() in equipos_betano]
OBJ = os.environ.get("CIERRE_OBJETIVO")
if CIERRE and OBJ and os.path.exists(OBJ):
    # Desde el 21/12/2026 (cierre v2): solo los partidos elegidos por scripts/cierre_necesario.py, emparejados por
    # equipos y por hora de inicio (±15 min), y que todavía no empiezan. Nunca se piden partidos ya empezados.
    objetivo = json.load(open(OBJ, encoding="utf-8")).get("partidos", [])

    def _coincide(e, o):
        pt = o["partido"].lower()
        ini = datetime.fromisoformat(o["inicio"].replace("Z", "+00:00"))
        com = datetime.fromisoformat(e["commence_time"].replace("Z", "+00:00"))
        return (e["home_team"].lower() in pt and e["away_team"].lower() in pt
                and abs((com - ini).total_seconds()) <= 15 * 60)

    proximos = [e for e in proximos if any(_coincide(e, o) for o in objetivo)]
    sin_evento = [o["partido"] for o in objetivo if not any(_coincide(e, o) for e in proximos)]
    print(f"Cierre v2: {len(proximos)} eventos de The Odds API para {len(objetivo)} partidos objetivo")
    if sin_evento:
        print(f"::warning::Sin evento en The Odds API (sin precio justo de cierre): {', '.join(sin_evento)}")
elif CIERRE:
    import csv
    hoy_et = datetime.now(timezone(timedelta(hours=-5))).date().isoformat()
    with open(os.path.join(ROOT, "data", "registro", "props.csv"), encoding="utf-8") as f:
        con_pick = {r["partido"].lower() for r in csv.DictReader(f)
                    if r["fecha_et"] == hoy_et and r["clase"] in ("valor", "buena", "limpia") and not r["resultado"]}
    proximos = [e for e in proximos if any(e["home_team"].lower() in pt and e["away_team"].lower() in pt for pt in con_pick)]
    # desde el 15/12: solo los partidos que empiezan dentro de VENTANA_MIN minutos (el cierre corre 2 veces por noche)
    ventana = timedelta(minutes=int(os.environ.get("VENTANA_MIN") or 150))
    proximos = [e for e in proximos if datetime.fromisoformat(e["commence_time"].replace("Z", "+00:00")) <= ahora + ventana]
    print(f"Cierre: {len(proximos)} partidos con props Valor/Buena/Limpia")
salida = {"descargado": datetime.now(CHILE).isoformat(), "mercados": MERCADOS,
          "regiones": REGIONES, "casas_pedidas": CASAS, "cierre": CIERRE, "partidos": []}
for ev in proximos[:MAX]:
    donde = f"bookmakers={CASAS}" if CASAS != "-" else f"regions={REGIONES}"
    url = (f"{BASE}/events/{ev['id']}/odds?apiKey={KEY}&{donde}"
           f"&markets={MERCADOS}&oddsFormat=decimal")
    res = get(url, salir=(CASAS == "-"))
    if res is None:  # si la API rechaza la lista de casas, se vuelve a la región "us" de antes
        print("La lista de casas falló; se usa la región us.", file=sys.stderr)
        CASAS = "-"
        res = get(f"{BASE}/events/{ev['id']}/odds?apiKey={KEY}&regions={REGIONES}&markets={MERCADOS}&oddsFormat=decimal")
    salida["partidos"].append(res)
salida["credito"] = credito
salida["partidos_disponibles"] = len(proximos)
salida["eventos_api_12h"] = eventos_12h

hoy = datetime.now(CHILE)
carpeta = os.path.join(ROOT, "data", "referencia", hoy.strftime("%Y-%m-%d"))
os.makedirs(carpeta, exist_ok=True)
with open(os.path.join(carpeta, hoy.strftime("%H%M") + ("_nba_props_cierre.json" if CIERRE else "_nba_props.json")), "w", encoding="utf-8") as f:
    json.dump(salida, f, ensure_ascii=False, indent=1)
if not (CIERRE and not credito.get("restantes")):  # un cierre sin saldo leído no pisa el último saldo conocido
    with open(os.path.join(ROOT, "data", "referencia", "ultimo_nba_props.json"), "w", encoding="utf-8") as f:
        json.dump(salida, f, ensure_ascii=False, indent=1)

casas = sorted({b["key"] for p in salida["partidos"] for b in p.get("bookmakers", [])})
print(f"Partidos próximos: {len(proximos)} · descargados: {len(salida['partidos'])}")
print(f"Casas con props: {', '.join(casas) or 'ninguna'}")
print(f"Crédito: usados {credito.get('usados')} · restantes {credito.get('restantes')}")
