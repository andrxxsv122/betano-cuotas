"""Cartelera NBA desde ESPN (gratis) -> data/operacion/calendario.json (desde el 22/12/2026).

Solo metadato operativo (presupuesto, cobertura y auditoría). No es entrada del motor.
Si ESPN falla se conserva la copia anterior y el programa avisa sin detener nada.
"""
import json
import os
import sys
import time
import urllib.request
from datetime import datetime, timedelta, timezone
from zoneinfo import ZoneInfo

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RUTA = os.path.join(ROOT, "data", "operacion", "calendario.json")
SB = "https://site.api.espn.com/apis/site/v2/sports/basketball/nba/scoreboard"
SCL = ZoneInfo("America/Santiago")


def iso(x):
    return datetime.fromisoformat(str(x).replace("Z", "+00:00"))


def jornada(inicio):
    """Día de juego en Chile: un partido que empieza antes de las 06:00 pertenece a la jornada anterior."""
    return (iso(inicio).astimezone(SCL) - timedelta(hours=6)).date().isoformat()


def leer(ruta=RUTA):
    try:
        return json.load(open(ruta, encoding="utf-8")).get("partidos", [])
    except (OSError, json.JSONDecodeError):
        return []


def de_jornada(partidos, fecha):
    return [p for p in partidos if jornada(p["inicio"]) == fecha and p.get("estado") not in ("STATUS_POSTPONED", "STATUS_CANCELED")]


def convertir(j):
    out = []
    for ev in j.get("events", []):
        lados = {c.get("homeAway"): (c.get("team") or {}).get("displayName") for c in ev["competitions"][0]["competitors"]}
        tipo = (ev.get("status") or {}).get("type") or {}
        out.append({"id": ev["id"], "inicio": ev["date"], "local": lados.get("home"), "visita": lados.get("away"),
                    "estado": tipo.get("name"), "terminado": bool(tipo.get("completed"))})
    return out


def bajar(desde, hasta):
    """Un día por consulta (ESPN rechaza rangos largos). Si algún día falla se devuelve None: no se guarda a medias."""
    out = {}
    d = desde
    while d <= hasta:
        dia = _bajar_dia(d)
        if dia is None:
            return None
        out.update({p["id"]: p for p in dia})
        d += timedelta(days=1)
    return list(out.values())


def _bajar_dia(d):
    url = f"{SB}?dates={d:%Y%m%d}"
    for i in range(3):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
            with urllib.request.urlopen(req, timeout=40) as r:
                return convertir(json.loads(r.read()))
        except Exception as e:  # noqa: BLE001
            print(f"ESPN calendario, {d}, intento {i + 1}: {type(e).__name__} {getattr(e, 'code', '')}", file=sys.stderr)
            time.sleep(3 + 4 * i)
    return None


def main():
    hoy = datetime.now(timezone.utc).date()
    ps = bajar(hoy - timedelta(days=3), hoy + timedelta(days=35))
    if not ps:
        print("::warning::No se pudo actualizar la cartelera de ESPN; se conserva la anterior.")
        return
    os.makedirs(os.path.dirname(RUTA), exist_ok=True)
    with open(RUTA, "w", encoding="utf-8") as f:
        json.dump({"generado": datetime.now(SCL).isoformat(timespec="seconds"), "partidos": sorted(ps, key=lambda p: (p["inicio"], p["id"]))},
                  f, ensure_ascii=False, indent=0)
    print(f"Cartelera: {len(ps)} partidos · jornada de hoy: {len(de_jornada(ps, datetime.now(SCL).date().isoformat()))}")


if __name__ == "__main__":
    main()
