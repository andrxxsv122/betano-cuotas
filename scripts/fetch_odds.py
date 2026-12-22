"""Descarga cuotas de Betano Chile vía Apify y las guarda en data/.

Variables de entorno:
  APIFY_TOKEN   token de Apify (secreto de GitHub)
  DEPORTE       futbol | nba | basket | tenis (o el nombre en inglés de Betano: football, basketball, tennis...)
  MODO          "resumen" (mercados principales, barato) o "completo" (todos los mercados)
  HORAS         ventana de tiempo: 3, 12 o 24 (por defecto 24)
  BUSQUEDA      equipos/jugadores/partidos separados por coma (opcional; activa modo completo)
  MAX_EVENTOS   tope de partidos (opcional; por defecto config.json). Lo calcula scripts/presupuesto.py
  LIGAS         ligas separadas por coma (opcional; si no, usa config.json)
"""
import json
import os
import sys
import urllib.request
import urllib.error
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ACTOR = "blackfalcondata~betano-scraper"
CHILE = ZoneInfo("America/Santiago")  # respeta el cambio de hora
ALIASES = {
    "futbol": "futbol", "fútbol": "futbol", "football": "futbol", "soccer": "futbol",
    "nba": "nba",
    "basket": "basket", "basquet": "basket", "básquet": "basket", "basketball": "basket",
    "tenis": "tenis", "tennis": "tenis",
}


def load_config():
    with open(os.path.join(ROOT, "config.json"), encoding="utf-8") as f:
        return json.load(f)


def split_list(value):
    return [x.strip() for x in (value or "").split(",") if x.strip()]


def resolve_sport(cfg, deporte):
    key = ALIASES.get(deporte.lower(), deporte.lower())
    if key in cfg["deportes"]:
        return key, cfg["deportes"][key]
    # deporte no configurado: se pasa tal cual a Betano, todas las ligas
    return key, {"betano": key, "ligas": []}


def build_input(cfg, sport_cfg, mode, horas, busqueda, ligas):
    inp = {
        "country": cfg["pais"],
        "sport": sport_cfg["betano"],
        "hoursAhead": str(horas),
        "maxEvents": cfg["max_partidos_completo"] if mode == "completo" else cfg["max_partidos_resumen"],
        "markets": cfg["mercados_completo"] if mode == "completo" else ["main"],
    }
    if (os.environ.get("MAX_EVENTOS") or "").isdigit():
        inp["maxEvents"] = max(1, int(os.environ["MAX_EVENTOS"]))
    if busqueda:
        inp["searchQueries"] = busqueda
    elif ligas or sport_cfg["ligas"]:
        inp["leagues"] = ligas or sport_cfg["ligas"]
    else:
        inp["allLeagues"] = True
    return inp


def run_actor(token, actor_input):
    url = (
        f"https://api.apify.com/v2/acts/{ACTOR}/run-sync-get-dataset-items"
        f"?timeout=280"
    )
    req = urllib.request.Request(
        url,
        data=json.dumps(actor_input).encode("utf-8"),
        headers={"Content-Type": "application/json", "Authorization": f"Bearer {token}"},
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=300) as resp:
            return json.loads(resp.read().decode("utf-8"))
    except urllib.error.HTTPError as e:
        body = e.read().decode("utf-8", "replace")[:2000]
        print(f"Error HTTP {e.code} de Apify:\n{body}", file=sys.stderr)
        # 402/403 = cupo mensual agotado o cuenta bloqueada: reintentar no sirve (código 3)
        sys.exit(3 if e.code in (402, 403) else 1)


def parse_time(iso):
    try:
        return datetime.fromisoformat(iso.replace("Z", "+00:00")).astimezone(CHILE)
    except (AttributeError, ValueError):
        return None


def fmt_time(iso):
    dt = parse_time(iso)
    return dt.strftime("%d/%m %H:%M") if dt else "?"


def in_window(ev, now, horas):
    if ev.get("isLive"):
        return True
    dt = parse_time(ev.get("startTime"))
    return dt is None or dt <= now + timedelta(hours=horas)


def to_markdown(events, sport, mode, generated):
    lines = [
        f"# Cuotas Betano Chile — {sport} — {generated.strftime('%d/%m/%Y %H:%M')} (hora Chile)",
        f"Modo: {mode} · Eventos: {len(events)}",
        "",
    ]
    by_league = {}
    for ev in events:
        by_league.setdefault(ev.get("leagueName") or "Sin liga", []).append(ev)
    for league, evs in sorted(by_league.items()):
        lines.append(f"## {league}")
        for ev in sorted(evs, key=lambda e: e.get("startTime") or ""):
            name = ev.get("name") or f"{ev.get('homeTeam')} - {ev.get('awayTeam')}"
            live = " · EN VIVO" if ev.get("isLive") else ""
            lines.append(f"### {name} · {fmt_time(ev.get('startTime'))}{live}")
            for m in ev.get("markets") or []:
                parts = []
                for s in m.get("selections") or []:
                    label = s.get("name") or "?"
                    if s.get("line") not in (None, "") and str(s["line"]) not in label:
                        label = f"{label} {s['line']}"
                    if s.get("player"):
                        label = f"{s['player']}: {label}"
                    parts.append(f"{label} {s.get('price')}")
                lines.append(f"- **{m.get('name')}**: " + " | ".join(parts))
            lines.append("")
    return "\n".join(lines)


def main():
    token = os.environ.get("APIFY_TOKEN")
    if not token:
        sys.exit("Falta APIFY_TOKEN")
    cfg = load_config()
    sport, sport_cfg = resolve_sport(cfg, (os.environ.get("DEPORTE") or "futbol").strip())
    mode = (os.environ.get("MODO") or "resumen").strip().lower()
    horas = int((os.environ.get("HORAS") or "24").strip())
    if horas not in (3, 12, 24):
        horas = 24
    busqueda = split_list(os.environ.get("BUSQUEDA"))
    ligas = split_list(os.environ.get("LIGAS"))
    if busqueda and mode == "resumen":
        mode = "completo"  # partidos puntuales: todos los mercados

    actor_input = build_input(cfg, sport_cfg, mode, horas, busqueda, ligas)
    print("Input:", json.dumps(actor_input, ensure_ascii=False))
    events = run_actor(token, actor_input)
    if isinstance(events, dict):
        events = events.get("items") or events.get("events") or []
    now = datetime.now(CHILE)
    print(f"Eventos de Apify (sin filtrar): {len(events)}")
    events = [e for e in events if not e.get("outright") and "(SRL)" not in (e.get("name") or "")]
    if not busqueda:
        events = [e for e in events if in_window(e, now, horas)]
    print(f"Eventos recibidos: {len(events)}")

    day_dir = os.path.join(ROOT, "data", now.strftime("%Y-%m-%d"))
    os.makedirs(day_dir, exist_ok=True)
    stem = f"{now.strftime('%H%M')}_{sport}_{mode}"
    payload = {"generado": now.isoformat(), "deporte": sport, "modo": mode,
               "input": actor_input, "partidos": events}
    md = to_markdown(events, sport, mode, now)

    targets = [os.path.join(day_dir, stem), os.path.join(ROOT, "data", f"ultimo_{sport}"),
               os.path.join(ROOT, "data", "ultimo")]
    for base in targets:
        with open(base + ".json", "w", encoding="utf-8") as f:
            json.dump(payload, f, ensure_ascii=False, indent=1)
        with open(base + ".md", "w", encoding="utf-8") as f:
            f.write(md)


if __name__ == "__main__":
    main()
