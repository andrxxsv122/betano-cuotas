"""Prueba de cobertura de ESPN para fútbol: qué estadísticas por jugador y por equipo trae cada liga.

Para cada liga busca un partido terminado en los últimos 14 días, baja su resumen y guarda
qué campos existen (remates, remates al arco, faltas, tarjetas, córners, alineaciones, árbitro).
Salida: data/prueba_espn_futbol/cobertura.json
"""
import json
import os
import time
import urllib.request
from datetime import date, timedelta

UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) Chrome/131.0"
BASE = "https://site.api.espn.com/apis/site/v2/sports/soccer"
LIGAS = (os.environ.get("LIGAS") or
         "eng.1,esp.1,ita.1,ger.1,fra.1,por.1,uefa.champions,uefa.europa,chi.1,arg.1,mex.1,par.1,bra.1,"
         "conmebol.libertadores,conmebol.sudamericana,usa.1,ned.1,tur.1,eng.2,sco.1").split(",")
OUT = "data/prueba_espn_futbol"


def get(url):
    for i in range(3):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": UA})
            with urllib.request.urlopen(req, timeout=30) as r:
                return json.loads(r.read())
        except Exception as e:  # noqa: BLE001
            err = str(e)
            time.sleep(2 + 3 * i)
    return {"_error": err}


def partido_terminado(liga):
    hoy = date.today()
    for d in range(1, 15):
        dia = (hoy - timedelta(days=d)).strftime("%Y%m%d")
        sb = get(f"{BASE}/{liga}/scoreboard?dates={dia}")
        for ev in sb.get("events", []) or []:
            if (ev.get("status") or {}).get("type", {}).get("completed"):
                return ev
    return None


def cobertura(liga):
    ev = partido_terminado(liga)
    if not ev:
        return {"liga": liga, "partido": None}
    s = get(f"{BASE}/{liga}/summary?event={ev['id']}")
    res = {"liga": liga, "partido": ev.get("name"), "fecha": ev.get("date"), "id": ev["id"]}
    # Estadísticas de equipo
    eq = []
    for t in (s.get("boxscore") or {}).get("teams", []) or []:
        eq.append({st.get("name"): st.get("displayValue") for st in t.get("statistics", []) or []})
    res["equipo_campos"] = sorted(set().union(*[set(e) for e in eq])) if eq else []
    res["equipo_ejemplo"] = eq[:1]
    # Jugadores (rosters con estadísticas por jugador)
    campos_j, n_j, ejemplo = set(), 0, None
    for r in s.get("rosters", []) or []:
        for p in r.get("roster", []) or []:
            stats = {st.get("name"): st.get("value", st.get("displayValue")) for st in p.get("stats", []) or []}
            if stats:
                n_j += 1
                campos_j |= set(stats)
                if ejemplo is None and p.get("starter"):
                    ejemplo = {"jugador": (p.get("athlete") or {}).get("displayName"),
                               "titular": p.get("starter"), "posicion": (p.get("position") or {}).get("abbreviation"),
                               "stats": stats}
    res["jugadores_con_stats"] = n_j
    res["jugador_campos"] = sorted(campos_j)
    res["jugador_ejemplo"] = ejemplo
    res["arbitro"] = [o.get("displayName") or o.get("fullName") for o in
                      ((s.get("gameInfo") or {}).get("officials") or [])]
    res["tiene_keyEvents"] = bool(s.get("keyEvents"))
    res["error"] = s.get("_error")
    return res


def main():
    os.makedirs(OUT, exist_ok=True)
    out = []
    for liga in LIGAS:
        c = cobertura(liga.strip())
        print(liga, c.get("partido"), "jugadores:", c.get("jugadores_con_stats"), "campos:", len(c.get("jugador_campos", [])))
        out.append(c)
    with open(f"{OUT}/cobertura.json", "w") as f:
        json.dump(out, f, ensure_ascii=False, indent=1)


if __name__ == "__main__":
    main()
