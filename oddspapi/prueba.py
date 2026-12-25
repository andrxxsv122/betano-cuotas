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
                    if p.get("price") is None:
                        continue
                    util = (p.get("active") is not False and m.get("marketActive") is not False
                            and b.get("suspended") is not True and b.get("bookmakerIsActive") is not False)
                    out.append(dict(mercado=c.get("marketName", f"id {mid}"), tipo=c.get("marketType", "?"),
                                    periodo=c.get("period", "?"), linea=c.get("handicap"), prop=bool(c.get("playerProp")),
                                    lado=nombres.get(str(oid), str(oid)), jugador=p.get("playerName"), cuota=p["price"],
                                    principal=bool(p.get("mainLine")), cambio=p.get("changedAt"), mid=str(mid), util=util))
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


def diagnostico(clave):
    """Dos consultas: Coolbet en 5 torneos de una vez y calendario NBA sin filtrar por casa. Más el catálogo."""
    ahora = dt.datetime.now(dt.timezone.utc)
    iso = "%Y-%m-%dT%H:%M:%SZ"
    catalogo = {str(m["marketId"]): m for m in get("markets", clave)}
    r = get("odds-by-tournaments", clave, tournamentIds="17,8,23,132,138", bookmaker=CASA, verbosity=3)
    evs = r if isinstance(r, list) else ([r] if "fixtureId" in r else list(r.values()))
    print("eventos devueltos:", len(evs), "| por torneo:", dict(collections.Counter(e.get("tournamentName") or e.get("tournamentId") for e in evs)))
    futuros = sorted((e for e in evs if e.get("statusId") == 0), key=lambda e: e["startTime"])
    mejor = None
    for e in futuros:
        fs = filas(e, catalogo)
        b = next((v for k, v in (e.get("bookmakerOdds") or {}).items() if k.split("+")[0] == CASA), {})
        cambios = sorted(f["cambio"] for f in fs if f["cambio"])
        if len(futuros) <= 70 or fs:
            print("  ", hora(e["startTime"]), "| torneo", e.get("tournamentId"), "|", e.get("participant1Name"), "-", e.get("participant2Name"),
                  "| activa", b.get("bookmakerIsActive"), "| suspendida", b.get("suspended"), "| selecciones", len(fs),
                  "| utilizables", sum(f["util"] for f in fs), "| props", sum(f["prop"] for f in fs), "| último cambio", hora(cambios[-1]) if cambios else "s/d")
        u = sum(f["util"] for f in fs)
        if u and (mejor is None or u > mejor[2]):
            mejor = (e, [f for f in fs if f["util"]], u)
    if mejor:
        informe("Mejor evento", mejor[0] | {"participant1Name": mejor[0].get("participant1Name"), "participant2Name": mejor[0].get("participant2Name")}, mejor[1], mejor[0])
    else:
        print("NINGÚN evento con selecciones utilizables de Coolbet.")
    nba = get("fixtures", clave, tournamentId=132, **{"from": ahora.strftime(iso), "to": (ahora + dt.timedelta(days=2)).strftime(iso)})
    print("NBA en calendario (48 h, sin filtrar por casa):", len(nba), "| con alguna cuota:", sum(bool(f.get("hasOdds")) for f in nba))


def main():
    clave = os.environ.get("ODDSPAPI_KEY", "").strip()
    if not clave:
        print("FALTA_CLAVE: el secreto ODDSPAPI_KEY no existe o está vacío.")
        return 2
    try:
        diagnostico(clave)
        cuenta = get("account", clave)
        for s in cuenta.get("subscriptions") or []:
            print("consultas usadas:", s.get("request_count"), "de", s.get("request_limit"))
    except ErrorAPI as e:
        print("ERROR", e)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
