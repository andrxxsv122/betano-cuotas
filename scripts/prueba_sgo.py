"""Prueba de SportsGameOdds (SGO) para el Prop Lab Fútbol.

Baja pocos partidos de fútbol (cada evento devuelto gasta 1 objeto del plan gratis,
2.500 al mes) y resume qué casas traen cada mercado y con cuántas casas hay los dos lados.

Variables de entorno:
  SGO_API_KEY   clave de SportsGameOdds (secreto de GitHub)
  LIGAS         leagueIDs separados por coma (por defecto las 5 grandes + Champions)
  POR_LIGA      máximo de partidos por liga (por defecto 2)
  HORAS         ventana desde ahora (por defecto 36)
"""
import json
import os
import sys
import urllib.error
import urllib.parse
import urllib.request
from collections import Counter, defaultdict
from datetime import datetime, timedelta, timezone

BASE = "https://api.sportsgameodds.com/v2"
OUT = "data/referencia_sgo"


def get(path, params, key):
    url = f"{BASE}/{path}?{urllib.parse.urlencode(params)}"
    req = urllib.request.Request(url, headers={"x-api-key": key, "Accept": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=60) as r:
            return json.loads(r.read().decode("utf-8"))
    except urllib.error.HTTPError as e:
        print(f"Error HTTP {e.code} en {path}: {e.read().decode('utf-8', 'replace')[:500]}", file=sys.stderr)
        return None


def resumir(ev):
    odds = ev.get("odds") or {}
    por_stat = defaultdict(lambda: {"props": 0, "casas": Counter(), "dos_lados_2mas": 0})
    lados = defaultdict(dict)  # base oddID sin lado -> lado -> set casas
    for odd_id, o in odds.items():
        stat = o.get("statID", "?")
        es_jugador = bool(o.get("playerID"))
        clave = f"{stat}{' (jugador)' if es_jugador else ''} [{o.get('betTypeID','?')}/{o.get('periodID','?')}]"
        casas = [b for b, v in (o.get("byBookmaker") or {}).items() if v.get("available", True)]
        por_stat[clave]["props"] += 1
        por_stat[clave]["casas"].update(casas)
        base = odd_id.rsplit("-", 1)[0]
        lados[(clave, base)][o.get("sideID", odd_id.rsplit("-", 1)[-1])] = set(casas)
    for (clave, _), sides in lados.items():
        if len(sides) == 2:
            a, b = list(sides.values())
            if len(a & b) >= 2:
                por_stat[clave]["dos_lados_2mas"] += 1
    return {
        "eventID": ev.get("eventID"),
        "liga": ev.get("leagueID"),
        "partido": f"{(ev.get('teams') or {}).get('home', {}).get('names', {}).get('long', '?')} vs "
                   f"{(ev.get('teams') or {}).get('away', {}).get('names', {}).get('long', '?')}",
        "inicio": (ev.get("status") or {}).get("startsAt"),
        "total_odds": len(odds),
        "mercados": {k: {"props": v["props"], "lineas_con_2+_casas_dos_lados": v["dos_lados_2mas"],
                         "casas": dict(v["casas"].most_common())}
                     for k, v in sorted(por_stat.items())},
    }


def main():
    key = os.environ.get("SGO_API_KEY")
    if not key:
        sys.exit("Falta SGO_API_KEY")
    ligas = os.environ.get("LIGAS") or "EPL,LA_LIGA,IT_SERIE_A,BUNDESLIGA,FR_LIGUE_1,UEFA_CHAMPIONS_LEAGUE"
    por_liga = int(os.environ.get("POR_LIGA") or 2)
    horas = int(os.environ.get("HORAS") or 36)
    ahora = datetime.now(timezone.utc)
    os.makedirs(OUT, exist_ok=True)

    # Ligas habilitadas para la clave (no gasta objetos de eventos)
    lg = get("leagues", {"sportID": "SOCCER"}, key)
    if lg is not None:
        with open(f"{OUT}/ligas.json", "w") as f:
            json.dump(lg, f, ensure_ascii=False, indent=1)

    crudo, resumen = [], []
    for liga in [l.strip() for l in ligas.split(",") if l.strip()]:
        data = get("events", {
            "leagueID": liga, "oddsAvailable": "true", "limit": por_liga,
            "startsAfter": ahora.isoformat(), "startsBefore": (ahora + timedelta(hours=horas)).isoformat(),
        }, key)
        evs = (data or {}).get("data") or []
        print(f"{liga}: {len(evs)} partidos")
        for ev in evs:
            crudo.append(ev)
            resumen.append(resumir(ev))

    sello = ahora.strftime("%Y-%m-%d_%H%M")
    with open(f"{OUT}/crudo_{sello}.json", "w") as f:
        json.dump(crudo, f, ensure_ascii=False)
    with open(f"{OUT}/resumen_{sello}.json", "w") as f:
        json.dump(resumen, f, ensure_ascii=False, indent=1)
    with open(f"{OUT}/ultimo_resumen.json", "w") as f:
        json.dump(resumen, f, ensure_ascii=False, indent=1)
    uso = get("account/usage", {}, key)
    if uso is not None:  # solo límites: la respuesta trae datos personales de la cuenta y el repositorio es público
        print("Límites SGO:", json.dumps((uso.get("data") or {}).get("rateLimits", {}).get("per-month", {})))
    print(f"Guardados {len(crudo)} partidos")


if __name__ == "__main__":
    main()
