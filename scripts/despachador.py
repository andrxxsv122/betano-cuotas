"""Despachador (desde el 22/12/2026): decide qué toca hacer AHORA. Sin red y sin gastar créditos.

Lo llaman dos relojes independientes (Cloudflare y el horario de GitHub) y la guardia de cierres. Da igual cuántas
veces o a qué hora lo llamen: decide por el estado guardado, así que un disparo repetido no repite trabajo y uno
atrasado recupera lo pendiente.

  python scripts/despachador.py decidir            -> tarea=cierre|diaria|liquidacion|lesiones|ninguna y auditor=true|false
  python scripts/despachador.py marcar <tarea> [estado]
  python scripts/despachador.py esperar            -> si falta poco para la diaria, espera hasta las 16:45

Una sola tarea que escribe por llamada, en este orden: cierre (tiene ventana de 20 min), diaria, liquidación, lesiones.
"""
import csv
import os
import sys
import time
from datetime import datetime, timedelta

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import calendario as CAL  # noqa: E402
import cierre_necesario as CN  # noqa: E402
import corrida_diaria as CD  # noqa: E402

MARCAS = os.path.join(CAL.ROOT, "data", "operacion", "tareas.csv")
COLS = ["fecha", "tarea", "turno", "hora", "estado", "reloj", "run_id"]
# turno -> (inicio, fin) en minutos desde las 00:00 de Chile. Dentro del intervalo se recupera un turno atrasado.
TURNOS = {
    "liquidacion": {"05:00": (300, 540), "09:00": (540, 1000)},
    "lesiones": {"12:00": (720, 1000), "19:30": (1170, 1290)},
    "auditor": {"09:30": (570, 1000), "17:45": (1065, 1400), "23:30": (1410, 1440)},
}
DIARIA_MIN = 16 * 60 + 45


def leer(ruta=MARCAS):
    return list(csv.DictReader(open(ruta, encoding="utf-8"))) if os.path.exists(ruta) else []


def turno_pendiente(tarea, t, marcas):
    m, f = t.hour * 60 + t.minute, t.date().isoformat()
    for turno, (a, b) in TURNOS[tarea].items():
        if a <= m < b:
            mias = [x for x in marcas if (x["fecha"], x["tarea"], x["turno"]) == (f, tarea, turno)]
            if any(x["estado"] == "ok" for x in mias) or len(mias) >= 3:  # 3 fallos: espera el turno siguiente
                return None
            return turno
    return None


def diaria_pendiente(t, marcas_diarias, cartelera):
    f = t.date().isoformat()
    if t.hour * 60 + t.minute < DIARIA_MIN or CD.completa_hoy(marcas_diarias, f):
        return False
    if not CD.puede_reintentar(marcas_diarias, f, t)[0]:
        return False
    dia = CAL.de_jornada(cartelera, f)
    return not dia or any(CAL.iso(p["inicio"]) > t for p in dia)  # todo empezado: ya no hay nada que capturar


def cierre_pendiente(t, filas, log, interruptor):
    return interruptor == "activo" and bool(CN.objetivo(filas, t, 10, 30, CN.ya_intentados(log)))


def decidir(t, marcas, marcas_diarias, cartelera, filas, log, interruptor):
    aud = turno_pendiente("auditor", t, marcas)
    if cierre_pendiente(t, filas, log, interruptor):
        return "cierre", "", aud
    if diaria_pendiente(t, marcas_diarias, cartelera):
        return "diaria", "", aud
    for tarea in ("liquidacion", "lesiones"):
        turno = turno_pendiente(tarea, t, marcas)
        if turno:
            return tarea, turno, aud
    return "ninguna", "", aud


def marcar(tarea, estado, t, ruta=MARCAS):
    turnos = TURNOS[tarea]
    m = t.hour * 60 + t.minute
    turno = next((k for k, (a, b) in turnos.items() if a <= m < b), "manual")
    os.makedirs(os.path.dirname(ruta), exist_ok=True)
    nuevo = not os.path.exists(ruta)
    with open(ruta, "a", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=COLS)
        if nuevo:
            w.writeheader()
        w.writerow({"fecha": t.date().isoformat(), "tarea": tarea, "turno": turno, "hora": f"{t:%H:%M:%S}", "estado": estado,
                    "reloj": os.environ.get("RELOJ", ""), "run_id": os.environ.get("RUN_ID", "")})


def main():
    modo = sys.argv[1]
    t = CD.ahora()
    if modo == "marcar":
        return marcar(sys.argv[2], sys.argv[3] if len(sys.argv) > 3 else "ok", t)
    if modo == "confirmar":  # segunda revisión, ya con el turno de escritura tomado: evita repetir lo que otro acaba de hacer
        sigue = os.environ.get("FORZAR") == "1" or bool(turno_pendiente(sys.argv[2], t, leer()))
        print(f"{sys.argv[2]}: {'sigue pendiente' if sigue else 'ya la hizo otra ejecución; se salta'}")
        return CD.salida(sigue="true" if sigue else "false")
    if modo == "esperar":
        seg = (t.replace(hour=16, minute=45, second=5, microsecond=0) - t).total_seconds()
        if 0 < seg <= 135 * 60 and not os.environ.get("SIMULAR_AHORA"):
            print(f"Este disparo llegó a las {t:%H:%M}: espera {seg / 60:.0f} min hasta las 16:45.", flush=True)
            time.sleep(seg)
        else:
            print(f"{t:%H:%M}: sin espera.")
        return None
    tarea, turno, aud = decidir(t, leer(), CD.leer_marcas(), CAL.leer(), CN.leer_csv(CN.CSV), CN.leer_csv(CN.LOG), CN.estado_interruptor())
    lineas = [f"Hora Chile: {t:%Y-%m-%d %H:%M:%S}{' (SIMULADA)' if os.environ.get('SIMULAR_AHORA') else ''} · reloj: {os.environ.get('RELOJ', '?')}",
              f"Tarea: {tarea}{' ' + turno if turno else ''} · auditor: {aud or 'no'}"]
    CD.resumen_paso("Despachador", lineas)
    CD.salida(tarea=tarea, turno=turno, auditor="true" if aud else "false")


if __name__ == "__main__":
    main()
