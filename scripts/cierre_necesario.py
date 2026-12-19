"""¿Hace falta una corrida de cierre ahora? (desde el 19/12/2026)

Responde "necesario=true" solo si hay props Valor/Buena/Limpia sin resultado cuyo partido empieza dentro de
VENTANA_MIN minutos y que todavía no tienen cuota de cierre. Si no hay nada que hacer, la corrida de cierre
termina sin llamar a Apify ni a The Odds API (cero créditos). Así el cierre es idempotente: dos disparos
seguidos no gastan dos veces por el mismo partido.

Escribe en $GITHUB_OUTPUT (si existe) y siempre imprime el detalle. No usa red.
"""
import csv
import os
import sys
from datetime import datetime, timedelta, timezone

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import reglas as RG  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CSV = os.path.join(ROOT, "data", "registro", "props.csv")


def pendientes(filas, ahora, ventana_min):
    lim = ahora + timedelta(minutes=ventana_min)
    out = []
    for r in filas:
        if r.get("clase") not in RG.RECOMENDABLES or r.get("resultado") or r.get("cuota_cierre"):
            continue
        try:
            ini = datetime.fromisoformat(r["inicio"].replace("Z", "+00:00"))
        except (KeyError, ValueError):
            continue
        if ahora < ini <= lim:
            out.append(r)
    return out


def main():
    ventana = int(os.environ.get("VENTANA_MIN") or 150)
    ahora = datetime.now(timezone.utc)
    filas = list(csv.DictReader(open(CSV, encoding="utf-8"))) if os.path.exists(CSV) else []
    xs = pendientes(filas, ahora, ventana)
    partidos = sorted({r["partido"] for r in xs})
    necesario = bool(xs)
    print(f"Cierre necesario: {necesario} · props {len(xs)} · partidos {partidos}")
    salida = os.environ.get("GITHUB_OUTPUT")
    if salida:
        with open(salida, "a") as fh:
            fh.write(f"necesario={'true' if necesario else 'false'}\n")


if __name__ == "__main__":
    main()
