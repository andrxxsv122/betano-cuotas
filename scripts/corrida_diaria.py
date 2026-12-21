"""Control de la corrida diaria en GitHub Actions (desde el 21/12/2026). Sin red.

  python scripts/corrida_diaria.py chequear   -> antes de gastar: ¿ya hay una corrida completa hoy? ¿hay créditos?
  python scripts/corrida_diaria.py cerrar     -> después de registrar: ¿la corrida quedó completa? Si sí, deja la
                                                 marca del día en data/registro/corridas_diarias.csv

Fecha = día en America/Santiago. Una sola corrida completa por día (las demás se saltan sin consultas externas),
salvo FORZAR=1 (segunda corrida pedida por el usuario). Nunca baja la cobertura para ahorrar créditos: las líneas
alternativas siguen activas; con saldo bajo solo avisa, y con menos de MIN_CREDITOS falla en rojo antes de gastar
(no compra nada). "cerrar" sale con código 1 si la corrida quedó incompleta (así no hay fallos silenciosos):
- el motor o la foto de Betano no son de hoy;
- Betano trae partidos NBA y no se registró ninguna prop hoy;
- Betano trae 0 partidos pero The Odds API lista partidos NBA en las próximas 12 h (Betano vacío por error);
- resumen.json no tiene el reporte ni los estados.
Variables: SIMULAR_AHORA (ISO), FORZAR, MIN_CREDITOS (20), AVISO_CREDITOS (150), EVENTO, RUN_ID.
"""
import csv
import json
import os
import sys
from datetime import datetime, timezone
from zoneinfo import ZoneInfo

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import cierre_necesario as CN  # noqa: E402  (saldo de créditos)

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SCL = ZoneInfo("America/Santiago")
MARCA = os.path.join(ROOT, "data", "registro", "corridas_diarias.csv")
COLS = ["fecha", "hora", "estado", "evento", "run_id", "partidos_betano", "props_motor", "filas_registradas_hoy",
        "eventos_odds_api_12h", "saldo_creditos", "detalle", "alertas_cobertura"]
COMPLETAS = ("ok", "sin_partidos")


def ahora():
    s = os.environ.get("SIMULAR_AHORA")
    d = datetime.fromisoformat(s) if s else datetime.now(timezone.utc)
    return (d if d.tzinfo else d.replace(tzinfo=SCL)).astimezone(SCL)


def leer_marcas(ruta=MARCA):
    return list(csv.DictReader(open(ruta, encoding="utf-8"))) if os.path.exists(ruta) else []


def completa_hoy(marcas, fecha):
    return any(m["fecha"] == fecha and m["estado"] in COMPLETAS for m in marcas)


def salida(**kv):
    if os.environ.get("GITHUB_OUTPUT"):
        with open(os.environ["GITHUB_OUTPUT"], "a") as fh:
            for k, v in kv.items():
                fh.write(f"{k}={v}\n")


def resumen_paso(titulo, lineas):
    print("\n".join(lineas))
    if os.environ.get("GITHUB_STEP_SUMMARY"):
        with open(os.environ["GITHUB_STEP_SUMMARY"], "a", encoding="utf-8") as fh:
            fh.write(f"### {titulo}\n\n```\n" + "\n".join(lineas) + "\n```\n")


def chequear():
    t = ahora()
    fecha = t.date().isoformat()
    forzar = os.environ.get("FORZAR") == "1"
    ya = completa_hoy(leer_marcas(), fecha)
    saldo, fuente = CN.saldo_creditos()
    minimo = int(os.environ.get("MIN_CREDITOS") or 20)
    aviso = int(os.environ.get("AVISO_CREDITOS") or 150)
    lineas = [f"Hora Chile: {t:%Y-%m-%d %H:%M:%S %Z}{' (SIMULADA)' if os.environ.get('SIMULAR_AHORA') else ''}",
              f"Corrida completa de hoy ya registrada: {'sí' if ya else 'no'} · forzar: {'sí' if forzar else 'no'}",
              f"Saldo The Odds API: {saldo} ({fuente}) · mínimo para correr {minimo} · aviso bajo {aviso}"]
    correr = forzar or not ya
    if correr and saldo is not None and saldo < minimo:
        resumen_paso("Corrida diaria: control previo", lineas + ["NO SE CORRE: créditos insuficientes (no se compra nada)."])
        print(f"::error::Créditos de The Odds API insuficientes ({saldo} < {minimo}). Hay que recargar; no se registró el día.")
        salida(correr="false", fecha=fecha)
        sys.exit(1)
    if saldo is None:
        print("::warning::No hay saldo de créditos verificable; se corre igual (la API rechazará si no hay crédito).")
    elif saldo < aviso:
        print(f"::warning::Créditos bajos: {saldo}. Conviene evaluar una recarga (no se compra nada automáticamente).")
    lineas.append(f"Decisión: {'CORRER' if correr else 'SALTAR (ya hay una corrida completa hoy; sin consultas externas)'}")
    resumen_paso("Corrida diaria: control previo", lineas)
    salida(correr="true" if correr else "false", fecha=fecha)


def _fecha_local(iso):
    try:
        d = datetime.fromisoformat(str(iso).replace("Z", "+00:00"))
    except ValueError:
        return None
    return (d if d.tzinfo else d.replace(tzinfo=SCL)).astimezone(SCL).date().isoformat()


def evaluar_cierre(fecha, motor, betano, registro, resumen, ref):
    """Devuelve (estado, detalle, métricas). estado: ok | sin_partidos | incompleta."""
    errores = []
    if _fecha_local(motor.get("generado")) != fecha:
        errores.append(f"motor no es de hoy ({motor.get('generado')})")
    if _fecha_local(betano.get("generado")) != fecha:
        errores.append(f"foto de Betano no es de hoy ({betano.get('generado')})")
    partidos = len(betano.get("partidos") or [])
    props = len(motor.get("props") or [])
    hoy = sum(1 for r in registro if _fecha_local(r.get("registrado")) == fecha)
    ev12 = ref.get("eventos_api_12h")
    if partidos and props and hoy == 0:
        errores.append(f"Betano trae {partidos} partidos y el motor {props} props, pero no se registró ninguna hoy")
    if partidos == 0 and ev12:
        errores.append(f"Betano trae 0 partidos y The Odds API lista {ev12} partidos NBA en 12 h")
    if not (resumen.get("reporte") and resumen.get("estados")):
        errores.append("resumen.json sin reporte o sin estados")
    m = {"partidos_betano": partidos, "props_motor": props, "filas_registradas_hoy": hoy,
         "eventos_odds_api_12h": "" if ev12 is None else ev12}
    if errores:
        return "incompleta", "; ".join(errores), m
    return ("ok" if partidos else "sin_partidos"), "", m


def _json(ruta):
    try:
        return json.load(open(ruta, encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return {}


def cerrar():
    t = ahora()
    fecha = t.date().isoformat()
    motor = _json(os.path.join(ROOT, "data", "motor", "ultimo.json"))
    betano = _json(os.path.join(ROOT, "data", "ultimo_nba.json"))
    resumen = _json(os.path.join(ROOT, "data", "registro", "resumen.json"))
    ref = _json(os.path.join(ROOT, "data", "referencia", "ultimo_nba_props.json"))
    ruta_reg = os.path.join(ROOT, "data", "registro", "props.csv")
    registro = list(csv.DictReader(open(ruta_reg, encoding="utf-8"))) if os.path.exists(ruta_reg) else []
    estado, detalle, m = evaluar_cierre(fecha, motor, betano, registro, resumen, ref)
    # Cobertura de props por partido (desde el 21/12/2026): solo avisa; un error aquí nunca detiene la corrida.
    n_alertas = ""
    try:
        import cobertura_props as COB  # noqa: E402
        filas_cob, alertas = COB.calcular(betano, motor, registro, ref, fecha)
        COB.guardar(filas_cob, alertas, t, escribir=not os.environ.get("SIMULAR_AHORA"))
        n_alertas = len(alertas)
    except Exception as e:  # noqa: BLE001
        print(f"::warning::No se pudo calcular la cobertura de props: {e}")
    saldo, _ = CN.saldo_creditos()
    fila = {"fecha": fecha, "hora": f"{t:%H:%M:%S}", "estado": estado, "evento": os.environ.get("EVENTO", ""),
            "run_id": os.environ.get("RUN_ID", ""), "saldo_creditos": "" if saldo is None else saldo,
            "detalle": detalle, "alertas_cobertura": n_alertas, **m}
    if os.environ.get("SIMULAR_AHORA"):
        print("SIMULACIÓN: no se escribe la marca.")
    else:
        nuevo = not os.path.exists(MARCA)
        with open(MARCA, "a", newline="", encoding="utf-8") as f:
            w = csv.DictWriter(f, fieldnames=COLS)
            if nuevo:
                w.writeheader()
            w.writerow(fila)
    resumen_paso("Corrida diaria: comprobación final", [f"{k}: {v}" for k, v in fila.items()])
    if estado == "incompleta":
        print(f"::error::Corrida diaria incompleta: {detalle}")
        sys.exit(1)


if __name__ == "__main__":
    {"chequear": chequear, "cerrar": cerrar}[sys.argv[1]]()
