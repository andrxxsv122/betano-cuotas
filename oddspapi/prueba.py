"""Prueba de cuotas de Coolbet vía OddsPapi v4 (solo biblioteca estándar).

El repositorio es público: este script NO guarda cuotas en archivos ni imprime la clave.
Solo muestra conteos y una muestra corta de un partido por torneo para compararla con una captura.
Consultas que gastan cuota: 1 (markets) + hasta 2 por torneo (fixtures y odds).
"""
import collections, datetime as dt, json, os, sys, time, urllib.error, urllib.parse, urllib.request

BASE = "https://api.oddspapi.io/v4"
TORNEOS = {"NBA": 132, "Premier League": 17}
CASA = "coolbet"
CHILE = dt.timezone(dt.timedelta(hours=-3))
MUESTRA_PROPS = 6


class ErrorAPI(Exception):
    pass


def limpiar(texto, clave):
    return texto.replace(clave, "***") if clave else texto


def get(ruta, clave, **params):
    q = urllib.parse.urlencode(dict(params, apiKey=clave))
    req = urllib.request.Request(f"{BASE}/{ruta}?{q}", headers={"User-Agent": "cuotas-personal/0.1", "Accept": "application/json"})
    time.sleep(1.2)
    try:
        with urllib.request.urlopen(req, timeout=120) as r:
            return json.load(r)
    except urllib.error.HTTPError as e:
        if e.code == 404 and ruta == "fixtures":
            return []
        cuerpo = limpiar(e.read(400).decode("utf-8", "replace"), clave)
        raise ErrorAPI(f"{ruta}: HTTP {e.code} {cuerpo}") from None
    except urllib.error.URLError as e:
        raise ErrorAPI(f"{ruta}: {limpiar(str(e.reason), clave)}") from None


def hora(iso):
    return dt.datetime.fromisoformat(iso.replace("Z", "+00:00")).astimezone(CHILE).strftime("%d/%m %H:%M")


def filas(odds, catalogo):
    """Una fila por selección activa de la casa."""
    out = []
    for casa, b in (odds.get("bookmakerOdds") or {}).items():
        if casa.split("+")[0] != CASA:
            continue
        for mid, m in (b.get("markets") or {}).items():
            c = catalogo.get(str(mid), {})
            nombres = {str(o["outcomeId"]): o["outcomeName"] for o in c.get("outcomes", [])}
            for oid, o in (m.get("outcomes") or {}).items():
                for p in (o.get("players") or {}).values():
                    if p.get("active") is False or p.get("price") is None:
                        continue
                    out.append(dict(mercado=c.get("marketName", f"id {mid}"), tipo=c.get("marketType", "?"),
                                    periodo=c.get("period", "?"), linea=c.get("handicap"), prop=bool(c.get("playerProp")),
                                    lado=nombres.get(str(oid), str(oid)), jugador=p.get("playerName"), cuota=p["price"],
                                    principal=bool(p.get("mainLine")), cambio=p.get("changedAt"), mid=str(mid)))
    return out


def linea(f):
    partes = [f["mercado"], f["periodo"], f"línea {f['linea']}", f["jugador"] or "", f["lado"], str(f["cuota"])]
    return "   " + " | ".join(x for x in partes if x)


def informe(nombre, fx, fs, odds):
    print(f"\n### {nombre}: {fx['participant1Name']} - {fx['participant2Name']} · {hora(fx['startTime'])} Chile")
    for casa, b in (odds.get("bookmakerOdds") or {}).items():
        print("  casa:", casa, "| activa:", b.get("bookmakerIsActive"), "| suspendida:", b.get("suspended"),
              "| sitio:", urllib.parse.urlsplit(b.get("fixturePath") or "").netloc or "no informado")
    if not fs:
        print("  Sin selecciones activas de Coolbet.")
        return
    cambios = sorted(f["cambio"] for f in fs if f["cambio"])
    print(f"  selecciones: {len(fs)} | mercados: {len({f['mid'] for f in fs})} | props: {sum(f['prop'] for f in fs)}"
          f" | jugadores: {len({f['jugador'] for f in fs if f['jugador']})} | último cambio: {hora(cambios[-1]) if cambios else 's/d'}")
    print("  por tipo:", dict(collections.Counter(f["tipo"] for f in fs).most_common(40)))
    print("  muestra principal:")
    tiempo = [f for f in fs if not f["prop"]]
    for f in ([f for f in tiempo if f["principal"]] or tiempo)[:14]:
        print(linea(f))
    print("  muestra de props:")
    for f in [f for f in fs if f["prop"]][:MUESTRA_PROPS]:
        print(linea(f))


def main():
    clave = os.environ.get("ODDSPAPI_KEY", "").strip()
    if not clave:
        print("FALTA_CLAVE: el secreto ODDSPAPI_KEY no existe o está vacío.")
        return 2
    try:
        cuenta = get("account", clave)
        actual = cuenta.get("current_subscription_id")
        for s in cuenta.get("subscriptions") or []:
            casas = json.dumps(s.get("bookmakers"))
            print("plan:", "vigente" if actual in s.values() else "otro", "| límite:", s.get("request_limit"),
                  "| usadas:", s.get("request_count"), "| nombra a coolbet:", CASA in casas.lower(), "| largo lista casas:", len(casas))
        ahora = dt.datetime.now(dt.timezone.utc)
        iso = "%Y-%m-%dT%H:%M:%SZ"
        catalogo = {str(m["marketId"]): m for m in get("markets", clave)}
        print("mercados en catálogo:", len(catalogo))
        for nombre, tid in TORNEOS.items():
            try:
                fxs = get("fixtures", clave, tournamentId=tid, **{"from": ahora.strftime(iso), "to": (ahora + dt.timedelta(days=3)).strftime(iso)},
                          statusId=0, hasOdds="true", bookmakers=CASA)
                fxs = sorted((f for f in fxs if f.get("statusId") == 0), key=lambda f: f["startTime"])
                print(f"\n== {nombre}: {len(fxs)} partidos con cuotas de Coolbet en 3 días")
                for f in fxs[:15]:
                    print("  ", hora(f["startTime"]), f["participant1Name"], "-", f["participant2Name"])
                if fxs:
                    odds = get("odds", clave, fixtureId=fxs[0]["fixtureId"], bookmakers=CASA, verbosity=3)
                    informe(nombre, fxs[0], filas(odds, catalogo), odds)
            except ErrorAPI as e:
                print(f"ERROR {nombre}: {e}")
    except ErrorAPI as e:
        print("ERROR", e)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
