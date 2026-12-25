"""Cuotas de Coolbet a pedido vía The Odds API v4 (solo biblioteca estándar).

Lee coolbet/pedido.json:
  deporte    alias (ver DEPORTES) o clave de The Odds API
  partidos   lista de textos "Equipo A - Equipo B" o un equipo; vacía = todos los no iniciados
  mercados   h2h (ganador), spreads (hándicap), totals (total) y otros por partido (alternate_spreads, btts...)
  listar     true = lista los mercados que Coolbet tiene en cada partido elegido (1 crédito por partido)
  tope       máximo de créditos de esta corrida
  reserva    saldo que nunca se toca (los créditos se comparten con Prop Lab)

El repositorio es público: no guarda cuotas en archivos. La salida queda en el registro de la corrida.
Las cuotas son de coolbet.com; antes de apostar se confirman en la página que usa el usuario.
"""
import collections, datetime as dt, hashlib, json, math, os, re, sys, unicodedata
import urllib.error, urllib.parse, urllib.request

VERSION = "1.0.0"
BASE = "https://api.the-odds-api.com/v4/sports"
CASA = "coolbet"
CHILE = dt.timezone(dt.timedelta(hours=-3))
DESTACADOS = ("h2h", "spreads", "totals")
DEPORTES = {
    "nba": "basketball_nba", "euroliga": "basketball_euroleague", "ncaab": "basketball_ncaab",
    "premier": "soccer_epl", "laliga": "soccer_spain_la_liga", "seriea": "soccer_italy_serie_a",
    "bundesliga": "soccer_germany_bundesliga", "ligue1": "soccer_france_ligue_one",
    "champions": "soccer_uefa_champs_league", "chile": "soccer_chile_campeonato", "mma": "mma_mixed_martial_arts",
}


class Alto(Exception):
    pass


def norm(t):
    t = "".join(c for c in unicodedata.normalize("NFKD", t or "") if not unicodedata.combining(c)).lower()
    return re.sub(r"[^a-z0-9]+", " ", t).strip()


def coincide(texto, equipo):
    """Todas las palabras del texto aparecen completas en el nombre del equipo."""
    p = norm(texto).split()
    return bool(p) and set(p) <= set(norm(equipo).split())


def elegir(evs, pedidos):
    """Un partido por texto. Rechaza textos sin coincidencia o ambiguos."""
    if not pedidos:
        return list(evs)
    out = []
    for t in pedidos:
        lados = [x for x in re.split(r"\s+(?:-|–|vs\.?|v)\s+", t.strip()) if x]
        if len(lados) == 2:
            a, b = lados
            hit = [e for e in evs if (coincide(a, e["home_team"]) and coincide(b, e["away_team"]))
                   or (coincide(b, e["home_team"]) and coincide(a, e["away_team"]))]
        else:
            hit = [e for e in evs if coincide(t, e["home_team"]) or coincide(t, e["away_team"])]
        if len(hit) != 1:
            raise Alto(f"'{t}': {len(hit)} coincidencias " + str([f"{e['home_team']} - {e['away_team']} {hora(e['commence_time'])}" for e in hit[:6]]))
        if hit[0] not in out:
            out.append(hit[0])
    return out


def costo(n_partidos, mercados, listar):
    dest = [m for m in mercados if m in DESTACADOS]
    otros = [m for m in mercados if m not in DESTACADOS]
    return len(dest) + n_partidos * (len(otros) + (1 if listar else 0))


def hora(iso):
    return dt.datetime.fromisoformat(iso.replace("Z", "+00:00")).astimezone(CHILE).strftime("%d/%m %H:%M")


def filas(ev, mercados):
    """Una fila por selección, con margen y probabilidad sin margen solo si el grupo está completo."""
    futbol = ev["sport_key"].startswith("soccer")
    out = []
    for m in mercados:
        grupos = collections.defaultdict(list)
        for o in m["outcomes"]:
            pt = o.get("point")
            if m["key"].endswith("spreads") and pt is not None:
                g = pt if o["name"] == ev["home_team"] else -pt   # línea vista desde el local
                g = 0.0 if g == 0 else g
            else:
                g = pt
            grupos[(o.get("description"), g)].append(o)
        esperado = 3 if futbol and m["key"].startswith("h2h") else 2
        for (desc, g), os_ in grupos.items():
            suma = math.fsum(1 / o["price"] for o in os_)
            nombres = {o["name"] for o in os_}
            completo = len(os_) == esperado == len(nombres) and suma >= 1
            for o in os_:
                out.append(dict(partido=f"{ev['home_team']} - {ev['away_team']}", inicio=hora(ev["commence_time"]),
                                mercado=m["key"], participante=desc, seleccion=o["name"], linea=o.get("point"), cuota=o["price"],
                                equilibrio=1 / o["price"], margen=suma - 1 if completo else None,
                                sin_margen=(1 / o["price"]) / suma if completo else None,
                                actualizado=hora(m["last_update"]) if m.get("last_update") else None))
    return out


class Cliente:
    def __init__(self, clave, tope, reserva):
        self.clave, self.tope, self.reserva, self.gastado, self.saldo = clave, tope, reserva, 0, None

    def get(self, ruta, precio, **params):
        if self.gastado + precio > self.tope:
            raise Alto(f"tope de {self.tope} créditos alcanzado antes de {ruta}")
        if precio and self.saldo is not None and self.saldo - precio < self.reserva:
            raise Alto(f"saldo {self.saldo}: se respeta la reserva de {self.reserva} para Prop Lab")
        url = f"{BASE}/{ruta}?" + urllib.parse.urlencode(dict(params, apiKey=self.clave))
        try:
            with urllib.request.urlopen(url, timeout=60) as r:
                if r.headers.get("x-requests-remaining") is not None:
                    self.saldo = int(float(r.headers["x-requests-remaining"]))
                if precio:
                    ult = r.headers.get("x-requests-last")
                    self.gastado += int(float(ult)) if ult is not None else precio
                return json.load(r)
        except urllib.error.HTTPError as e:
            self.gastado += precio
            raise Alto(f"{ruta}: HTTP {e.code} " + e.read(300).decode("utf-8", "replace").replace(self.clave, "***")) from None
        except urllib.error.URLError as e:
            self.gastado += precio
            raise Alto(f"{ruta}: " + str(e.reason).replace(self.clave, "***")) from None


def correr(pedido, api, ahora):
    dep = DEPORTES.get(norm(pedido["deporte"]).replace(" ", ""), pedido["deporte"])
    mercados = list(dict.fromkeys(pedido.get("mercados") or list(DESTACADOS)))
    evs = api.get(f"{dep}/events", 0)
    corte = ahora.strftime("%Y-%m-%dT%H:%M:%SZ")
    futuros = [e for e in evs if e["commence_time"] > corte]
    print(f"calendario {dep}: {len(evs)} partidos, {len(evs) - len(futuros)} ya iniciados (excluidos)")
    sel = elegir(futuros, pedido.get("partidos") or [])
    if not sel:
        raise Alto("sin partidos por jugar")
    otros = [m for m in mercados if m not in DESTACADOS]
    listar = bool(pedido.get("listar"))
    if (otros or listar) and not pedido.get("partidos"):
        raise Alto("para listar o pedir mercados adicionales hay que nombrar los partidos")
    c = costo(len(sel), mercados, listar)
    print(f"partidos: {len(sel)} | costo máximo: {c} | saldo: {api.saldo}")
    if c > api.tope:
        raise Alto(f"el pedido cuesta hasta {c} créditos y el tope es {api.tope}")
    if api.saldo is not None and api.saldo - c < api.reserva:
        raise Alto(f"saldo {api.saldo}: se respeta la reserva de {api.reserva} para Prop Lab")
    juntos = {e["id"]: [] for e in sel}
    dest = [m for m in mercados if m in DESTACADOS]
    if dest:
        extra = {"eventIds": ",".join(juntos)} if pedido.get("partidos") else {}
        for e in api.get(f"{dep}/odds", len(dest), bookmakers=CASA, markets=",".join(dest), oddsFormat="decimal", **extra):
            for b in e.get("bookmakers", []):
                if e["id"] in juntos and b["key"] == CASA:
                    juntos[e["id"]] += b["markets"]
    disponibles = {}
    for e in sel:
        if listar:
            r = api.get(f"{dep}/events/{e['id']}/markets", 1, bookmakers=CASA)
            disponibles[f"{e['home_team']} - {e['away_team']}"] = sorted(m["key"] for b in r.get("bookmakers", []) if b["key"] == CASA for m in b["markets"])
        if otros:
            r = api.get(f"{dep}/events/{e['id']}/odds", len(otros), bookmakers=CASA, markets=",".join(otros), oddsFormat="decimal")
            for b in r.get("bookmakers", []):
                if b["key"] == CASA:
                    juntos[e["id"]] += b["markets"]
    out = [f for e in sel for f in filas(e, juntos[e["id"]])]
    sin = [f"{e['home_team']} - {e['away_team']}" for e in sel if not juntos[e["id"]]]
    return dict(version=VERSION, casa=CASA, fuente="The Odds API v4 (coolbet.com)", deporte=dep, corte=ahora.astimezone(CHILE).isoformat(timespec="seconds"),
                mercados_pedidos=mercados, partidos=len(sel), sin_cuotas=sin, disponibles=disponibles, filas=out)


def main():
    clave = os.environ.get("ODDS_API_KEY", "").strip()
    if not clave:
        print("ERROR falta el secreto ODDS_API_KEY")
        return 2
    with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "pedido.json"), encoding="utf-8") as fh:
        pedido = json.load(fh)
    api = Cliente(clave, int(pedido.get("tope", 5)), int(pedido.get("reserva", 100)))
    cod = 0
    try:
        r = correr(pedido, api, dt.datetime.now(dt.timezone.utc))
        cuerpo = json.dumps(r, ensure_ascii=False, sort_keys=True)
        print("INICIO_JSON\n" + cuerpo + "\nFIN_JSON")
        print("sha256:", hashlib.sha256(cuerpo.encode()).hexdigest())
    except Alto as e:
        print("ERROR", e)
        cod = 1
    print("créditos gastados:", api.gastado, "| saldo:", api.saldo)
    return cod


if __name__ == "__main__":
    sys.exit(main())
