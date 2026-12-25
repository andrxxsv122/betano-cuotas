"""Prueba de Coolbet en The Odds API. Tope: 3 créditos (se comparten con Prop Lab).

1 crédito: ganador en Premier League · 1: ganador en NBA · 1: lista de mercados de un partido.
Repositorio público: no guarda cuotas ni imprime la clave; muestra solo una muestra corta para comparar.
"""
import datetime as dt, json, os, sys, urllib.error, urllib.parse, urllib.request

BASE = "https://api.the-odds-api.com/v4/sports"
CASA, TOPE = "coolbet", 3
CHILE = dt.timezone(dt.timedelta(hours=-3))
gastado, saldo = 0, None


def hora(iso):
    return dt.datetime.fromisoformat(iso.replace("Z", "+00:00")).astimezone(CHILE).strftime("%d/%m %H:%M")


def get(ruta, clave, costo, **params):
    global gastado, saldo
    if gastado + costo > TOPE:
        print("TOPE: no se consulta", ruta)
        return None
    url = f"{BASE}/{ruta}?" + urllib.parse.urlencode(dict(params, apiKey=clave))
    try:
        with urllib.request.urlopen(url, timeout=60) as r:
            gastado += int(float(r.headers.get("x-requests-last") or costo))
            saldo = r.headers.get("x-requests-remaining")
            return json.load(r)
    except urllib.error.HTTPError as e:
        gastado += costo
        print(f"ERROR {ruta}: HTTP {e.code}", e.read(300).decode("utf-8", "replace").replace(clave, "***"))
    except urllib.error.URLError as e:
        gastado += costo
        print(f"ERROR {ruta}:", str(e.reason).replace(clave, "***"))
    return None


def main():
    clave = os.environ.get("ODDS_API_KEY", "").strip()
    if not clave:
        print("FALTA_CLAVE")
        return 2
    print("ahora:", dt.datetime.now(CHILE).strftime("%d/%m %H:%M"), "Chile")
    con = {}
    for nombre, dep in (("Premier League", "soccer_epl"), ("NBA", "basketball_nba")):
        evs = get(f"{dep}/odds", clave, 1, bookmakers=CASA, markets="h2h", oddsFormat="decimal", includeLinks="true") or []
        ok = [e for e in evs if e.get("bookmakers")]
        con[dep] = ok
        print(f"\n== {nombre}: {len(evs)} partidos, {len(ok)} con Coolbet")
        for e in sorted(ok, key=lambda x: x["commence_time"])[:12]:
            b = e["bookmakers"][0]
            m = b["markets"][0]
            print("  ", hora(e["commence_time"]), "|", e["home_team"], "-", e["away_team"], "|",
                  " / ".join(f"{o['name']} {o['price']}" for o in m["outcomes"]), "| actualizado", hora(m.get("last_update") or b["last_update"]),
                  "| sitio", urllib.parse.urlsplit(b.get("link") or "").netloc or "s/d")
    dep = "basketball_nba" if con["basketball_nba"] else "soccer_epl"
    if con[dep]:
        futuros = [e for e in con[dep] if e["commence_time"] > dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")]
        e = min(futuros or con[dep], key=lambda x: x["commence_time"])
        r = get(f"{dep}/events/{e['id']}/markets", clave, 1, bookmakers=CASA) or {}
        print(f"\n== Mercados de Coolbet en {e['home_team']} - {e['away_team']}")
        for b in r.get("bookmakers", []):
            for m in b.get("markets", []):
                print("  ", m["key"], "|", hora(m["last_update"]) if m.get("last_update") else "s/d")
        if not r.get("bookmakers"):
            print("   ninguno informado")
    print("\ncréditos gastados:", gastado, "| restantes:", saldo)
    return 0


if __name__ == "__main__":
    sys.exit(main())
