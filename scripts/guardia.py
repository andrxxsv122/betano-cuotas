"""Guardia de cierres (desde el 22/12/2026): reloj interno, sin cron. Sin red salvo el aviso a GitHub.

Se lanza al terminar la corrida diaria, cuando ya se conocen los inicios de los partidos con selección. Duerme hasta
22 min antes de cada inicio y pide la tarea "cierre" al flujo de main con GITHUB_TOKEN. El trabajo y las protecciones
son las mismas de siempre: si otro reloj ya cerró ese partido, no se repite. Termina con el último partido.
"""
import json
import os
import sys
import time
import urllib.request
from datetime import datetime, timedelta, timezone

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import cierre_necesario as CN  # noqa: E402

ANTES = 22          # minutos antes del inicio
TOPE_H = 5.4        # un job de GitHub dura como máximo 6 h
FLUJO = "prop_lab_cierre_programado.yml"


def agenda(filas, log, ahora, antes=ANTES):
    """Horas (UTC) a las que hay que pedir un cierre."""
    hechos, inicios = CN.ya_intentados(log), set()
    for r in filas:
        if r.get("clase") in CN.RG.RECOMENDABLES and not r.get("resultado") and not r.get("cuota_cierre"):
            ini = CN._ini(r)
            if ini and ini > ahora + timedelta(minutes=10) and (r["partido"], r["inicio"]) not in hechos:
                inicios.add(ini)
    return sorted({max(ahora, i - timedelta(minutes=antes)) for i in inicios})


def pedir(tarea):
    repo, tok = os.environ["GITHUB_REPOSITORY"], os.environ["GH_TOKEN"]
    req = urllib.request.Request(f"https://api.github.com/repos/{repo}/actions/workflows/{FLUJO}/dispatches", method="POST",
                                 data=json.dumps({"ref": "main", "inputs": {"tarea": tarea, "reloj": "guardia"}}).encode(),
                                 headers={"Authorization": f"Bearer {tok}", "Accept": "application/vnd.github+json"})
    for i in range(3):
        try:
            with urllib.request.urlopen(req, timeout=30) as r:
                print(f"Pedido '{tarea}': HTTP {r.status}", flush=True)
                return True
        except OSError as e:
            print(f"::warning::Pedido '{tarea}' falló ({getattr(e, 'code', type(e).__name__)})", flush=True)
            time.sleep(10)
    return False


def main():
    sim = os.environ.get("SIMULAR_AHORA")
    ini = datetime.fromisoformat(sim).astimezone(timezone.utc) if sim else datetime.now(timezone.utc)
    horas = agenda(CN.leer_csv(CN.CSV), CN.leer_csv(CN.LOG), ini)
    print("Cierres previstos (Chile): " + (", ".join(h.astimezone(CN.SCL).strftime("%H:%M") for h in horas) or "ninguno"), flush=True)
    if sim:
        return
    fallo = False
    for h in horas:
        if h > ini + timedelta(hours=TOPE_H):
            time.sleep(max(0, (ini + timedelta(hours=TOPE_H) - datetime.now(timezone.utc)).total_seconds()))
            pedir("guardia")  # se releva a sí misma antes del límite de 6 h
            return
        time.sleep(max(0, (h - datetime.now(timezone.utc)).total_seconds()))
        fallo |= not pedir("cierre")
    sys.exit(1 if fallo else 0)


if __name__ == "__main__":
    main()
