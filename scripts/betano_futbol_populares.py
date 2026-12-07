"""Partidos populares de fútbol del día en Betano, con todos sus mercados.

1) Cartelera barata (modo resumen) de las ligas de LIGAS_POPULARES en las próximas HORAS.
2) Elige los N partidos con más mercados abiertos (Betano abre más mercados en los partidos más jugados),
   más los que se pidan en PARTIDOS ("Local - Visita", separados por coma).
3) Baja los mercados completos en tandas de 4 y guarda data/ultimo_futbol.json (modo completo).

Variables: APIFY_TOKEN, HORAS (12/24), N (por defecto 6), PARTIDOS (opcional), MIN_ANTES (minutos antes del
inicio para descartar, por defecto 20).
"""
import json
import os
import sys
from datetime import datetime, timedelta, timezone

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import fetch_odds as fo  # noqa: E402
from futbol_comun import LIGAS_EXCLUIR, sim_equipo  # noqa: E402

LIGAS_POPULARES = ["Primera División", "Premier League", "LaLiga", "Serie A", "Bundesliga", "Ligue 1",
                   "Champions League", "Europa League", "Conference League", "Copa Libertadores",
                   "Copa Sudamericana", "Primeira Liga", "Eredivisie", "Super Lig", "Championship",
                   "Liga Profesional", "Liga MX", "Brasileirao - Serie A", "MLS", "Copa del Rey",
                   "Coppa Italia", "DFB-Pokal", "FA Cup", "Premiership", "Copa Chile", "Copa Argentina"]


def main():
    token = os.environ.get("APIFY_TOKEN")
    if not token:
        sys.exit("Falta APIFY_TOKEN")
    cfg = fo.load_config()
    horas = int(os.environ.get("HORAS") or 24)
    n = int(os.environ.get("N") or 6)
    min_antes = int(os.environ.get("MIN_ANTES") or 20)
    pedidos = [x.strip() for x in (os.environ.get("PARTIDOS") or "").split(",") if x.strip()]
    ahora = datetime.now(fo.CHILE)
    sport = {"betano": "football", "ligas": LIGAS_POPULARES}
    cart = fo.run_actor(token, fo.build_input(cfg, sport, "resumen", horas, [], LIGAS_POPULARES))
    if isinstance(cart, dict):
        cart = cart.get("items") or []
    limite = datetime.now(timezone.utc) + timedelta(minutes=min_antes)
    validos = []
    for e in cart:
        if e.get("outright") or e.get("isLive") or LIGAS_EXCLUIR.search((e.get("leagueName") or "") + (e.get("name") or "")):
            continue
        t = fo.parse_time(e.get("startTime"))
        if not t or t.astimezone(timezone.utc) < limite or t > ahora + timedelta(hours=horas):
            continue
        validos.append(e)
    validos.sort(key=lambda e: -(e.get("totalMarketsAvailable") or 0))
    # "Popular" = Betano abre muchos mercados (con props de jugador suelen ser 300+)
    elegidos = [e for e in validos if (e.get("totalMarketsAvailable") or 0) >= 300][:n]
    for q in pedidos:  # partidos pedidos por el usuario
        partes = [x.strip() for x in q.split(" - ")]
        mejor = max(validos, key=lambda e: sim_equipo(partes[0], e.get("homeTeam")) +
                    (sim_equipo(partes[1], e.get("awayTeam")) if len(partes) > 1 else 0), default=None)
        if mejor and mejor not in elegidos:
            elegidos.append(mejor)
    print("Elegidos:")
    for e in elegidos:
        print(f"  {e.get('totalMarketsAvailable')} · {e.get('leagueName')} · {e.get('name')} · {fo.fmt_time(e.get('startTime'))}")
    completos = []
    def ya(e):
        return e["eventId"] in {c["eventId"] for c in completos}
    def mismo(a, b):
        return a.get("eventId") == b.get("eventId") or (
            sim_equipo(a.get("homeTeam"), b.get("homeTeam")) + sim_equipo(a.get("awayTeam"), b.get("awayTeam")) >= 3.2
            and (a.get("startTime") or "")[:10] == (b.get("startTime") or "")[:10])
    # Búsqueda de a 2 partidos (con 4 la búsqueda a veces devuelve otros partidos y no los pedidos)
    for i in range(0, len(elegidos), 2):
        tanda = elegidos[i:i + 2]
        evs = fo.run_actor(token, fo.build_input(cfg, sport, "completo", horas, [e["name"] for e in tanda], []))
        if isinstance(evs, dict):
            evs = evs.get("items") or []
        print(f"Búsqueda {[e['name'] for e in tanda]}: {len(evs)} eventos -> {[e.get('name') for e in evs][:8]}")
        for e in tanda:
            m = next((x for x in evs if mismo(e, x) and len(x.get("markets") or []) > 50), None)
            if m and not ya(m):
                completos.append(m)
    # Reintento uno por uno con el nombre del local, para los que falten
    for e in elegidos:
        if any(mismo(e, c) for c in completos):
            continue
        evs = fo.run_actor(token, fo.build_input(cfg, sport, "completo", horas, [e.get("homeTeam") or e["name"]], []))
        if isinstance(evs, dict):
            evs = evs.get("items") or []
        print(f"Reintento {e['name']}: {len(evs)} eventos -> {[x.get('name') for x in evs][:8]}")
        m = next((x for x in evs if mismo(e, x) and len(x.get("markets") or []) > 50), None)
        if m and not ya(m):
            completos.append(m)
    faltan = [e["name"] for e in elegidos if not any(mismo(e, c) for c in completos)]
    if faltan:
        print("Sin mercados completos:", faltan)
    payload = {"generado": ahora.isoformat(), "deporte": "futbol", "modo": "completo",
               "input": {"populares": n, "horas": horas, "pedidos": pedidos},
               "cartelera": [{"partido": e.get("name"), "liga": e.get("leagueName"), "inicio": e.get("startTime"),
                              "mercados": e.get("totalMarketsAvailable")} for e in validos[:40]],
               "partidos": completos}
    day_dir = os.path.join(fo.ROOT, "data", ahora.strftime("%Y-%m-%d"))
    os.makedirs(day_dir, exist_ok=True)
    for base in (os.path.join(day_dir, f"{ahora.strftime('%H%M')}_futbol_completo"),
                 os.path.join(fo.ROOT, "data", "ultimo_futbol")):
        with open(base + ".json", "w", encoding="utf-8") as f:
            json.dump(payload, f, ensure_ascii=False, indent=1)
        with open(base + ".md", "w", encoding="utf-8") as f:
            f.write(fo.to_markdown(completos, "futbol", "completo", ahora))
    print(f"Guardados {len(completos)} partidos completos")


if __name__ == "__main__":
    main()
