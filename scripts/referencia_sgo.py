"""Referencia de SportsGameOdds (SGO) para los partidos de fútbol de Betano en ligas habilitadas.

Lee data/ultimo_futbol.json, busca en SGO los partidos de las ligas con clave habilitada
(Champions y MLS en el plan gratis) y guarda data/referencia_sgo/ultimo.json con:
  equipo:  {eventId: {"<estad>|<quien>|<linea>": {"p_mas": prob sin margen, "casas": n, "dos_lados": n}}}
  jugador: {eventId: {"<nombre normalizado>|<col>|<n>": {"p": prob (un lado, estimada), "casas": [..]}}}
Cada partido devuelto gasta 1 objeto (2.500 gratis al mes).
"""
import json
import os
import sys
import urllib.error
import urllib.parse
import urllib.request
from collections import defaultdict
from datetime import datetime, timedelta, timezone

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from futbol_comun import ROOT, norm, sim_equipo  # noqa: E402

BASE = "https://api.sportsgameodds.com/v2"
OUT = os.path.join(ROOT, "data", "referencia_sgo")
# Nombre de liga en Betano -> leagueID de SGO
LIGAS = {"champions league": "UEFA_CHAMPIONS_LEAGUE", "uefa champions league": "UEFA_CHAMPIONS_LEAGUE",
         "mls": "MLS", "major league soccer": "MLS"}
STAT_EQ = {"cornerKicks": "corners", "points": "goles"}
STAT_J = {"shots": "remates", "shots_onGoal": "al_arco", "fouls": "faltas_com", "goalie_saves": "atajadas",
          "combinedCards": "tarjeta"}
MARGEN_UN_LADO = 0.06  # margen supuesto cuando solo hay un lado (precio estimado)


def get(path, params, key):
    url = f"{BASE}/{path}?{urllib.parse.urlencode(params)}"
    req = urllib.request.Request(url, headers={"x-api-key": key, "Accept": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=60) as r:
            return json.loads(r.read().decode("utf-8"))
    except urllib.error.HTTPError as e:
        print(f"Error HTTP {e.code} en {path}: {e.read().decode('utf-8', 'replace')[:300]}", file=sys.stderr)
        return None


def amer_a_prob(a):
    try:
        a = float(str(a).replace("+", ""))
    except (TypeError, ValueError):
        return None
    return 100 / (a + 100) if a > 0 else -a / (-a + 100)


def procesar(ev):
    odds = ev.get("odds") or {}
    jugadores = {pid: (p.get("name") or "") for pid, p in (ev.get("players") or {}).items()}
    eq, jug = {}, {}
    # Equipo: Más/Menos a la misma línea en cada casa -> sin margen por casa -> promedio
    por_linea = defaultdict(lambda: defaultdict(dict))  # (est, quien, linea) -> casa -> lado -> prob
    for oid, o in odds.items():
        stat, ent, per, bt = o.get("statID"), o.get("statEntityID"), o.get("periodID"), o.get("betTypeID")
        if o.get("playerID") or stat not in STAT_EQ or bt != "ou" or per not in ("game", "reg"):
            continue
        quien = {"all": "total", "home": "local", "away": "visita"}.get(ent)
        if not quien:
            continue
        lado = o.get("sideID")
        for casa, b in (o.get("byBookmaker") or {}).items():
            if not b.get("available", True) or b.get("overUnder") is None:
                continue
            p = amer_a_prob(b.get("odds"))
            if p:
                por_linea[(STAT_EQ[stat], quien, float(b["overUnder"]))][casa][lado] = p
    for (est, quien, linea), casas in por_linea.items():
        ps = [d["over"] / (d["over"] + d["under"]) for d in casas.values() if "over" in d and "under" in d]
        if ps:
            eq[f"{est}|{quien}|{linea}"] = {"p_mas": round(sum(ps) / len(ps), 4), "casas": len(casas),
                                            "dos_lados": len(ps)}
    # Jugador: solo lado Más/Sí; se descuenta un margen supuesto
    for oid, o in odds.items():
        stat, pid = o.get("statID"), o.get("playerID")
        if not pid or stat not in STAT_J or o.get("sideID") not in ("over", "yes"):
            continue
        nombre = norm(jugadores.get(pid) or pid.split("_1_")[0].replace("_", " "))
        for casa, b in (o.get("byBookmaker") or {}).items():
            if not b.get("available", True):
                continue
            if o.get("betTypeID") == "yn":
                n = 1
            else:
                try:
                    n = int(float(b.get("overUnder")) + 0.5)
                except (TypeError, ValueError):
                    continue
            p = amer_a_prob(b.get("odds"))
            if not p:
                continue
            k = f"{nombre}|{STAT_J[stat]}|{n}"
            d = jug.setdefault(k, {"ps": [], "casas": []})
            if casa not in d["casas"]:
                d["ps"].append(p * (1 - MARGEN_UN_LADO))
                d["casas"].append(casa)
    for d in jug.values():
        d["p"] = round(sum(d.pop("ps")) / len(d["casas"]), 4)
    return eq, jug


def main():
    key = os.environ.get("SGO_API_KEY")
    if not key:
        print("Sin SGO_API_KEY: no hay referencia")
        return
    bet = json.load(open(os.path.join(ROOT, "data", "ultimo_futbol.json"), encoding="utf-8"))
    por_liga = defaultdict(list)
    for p in bet.get("partidos", []):
        lid = LIGAS.get((p.get("leagueName") or "").strip().lower())
        if lid:
            por_liga[lid].append(p)
    salida = {"generado": datetime.now(timezone(timedelta(hours=-3))).isoformat(), "equipo": {}, "jugador": {},
              "partidos": {}}
    for lid, ps in por_liga.items():
        inicios = [datetime.fromisoformat(p["startTime"].replace("Z", "+00:00")) for p in ps]
        data = get("events", {"leagueID": lid, "oddsAvailable": "true", "limit": 30,
                              "startsAfter": (min(inicios) - timedelta(hours=2)).isoformat(),
                              "startsBefore": (max(inicios) + timedelta(hours=2)).isoformat()}, key)
        evs = (data or {}).get("data") or []
        for p in ps:
            mejor, ms = None, 0
            for ev in evs:
                t = ev.get("teams") or {}
                h = (t.get("home") or {}).get("names", {}).get("long", "")
                a = (t.get("away") or {}).get("names", {}).get("long", "")
                s = sim_equipo(p.get("homeTeam"), h) + sim_equipo(p.get("awayTeam"), a)
                if s > ms:
                    mejor, ms = ev, s
            if mejor and ms >= 2.6:
                eq, jug = procesar(mejor)
                salida["equipo"][p["eventId"]] = eq
                salida["jugador"][p["eventId"]] = jug
                salida["partidos"][p["eventId"]] = mejor.get("eventID")
        print(f"{lid}: {len(evs)} partidos en SGO, {len(ps)} en Betano")
    os.makedirs(OUT, exist_ok=True)
    with open(os.path.join(OUT, "ultimo.json"), "w", encoding="utf-8") as f:
        json.dump(salida, f, ensure_ascii=False)


if __name__ == "__main__":
    main()
