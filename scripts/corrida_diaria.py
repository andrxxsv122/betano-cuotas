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
Desde el 22/12/2026 (operación autónoma con planes gratuitos):
- Sin créditos de The Odds API la corrida sigue SIN referencia (modo parcial); ya no se detiene.
- Reintentos: como máximo MAX_INTENTOS (4) por día y con ESPERA_MIN (20) minutos entre uno y otro.
- El estado conserva el contrato que leen otros proyectos (ok | sin_partidos | incompleta). La calidad de la
  cobertura (completa, parcial, tardía) va en `detalle` y en data/operacion/cobertura_diaria.csv.
Variables: SIMULAR_AHORA (ISO), FORZAR, MIN_CREDITOS (20), AVISO_CREDITOS (150), EVENTO, RUN_ID.
"""
import csv
import json
import os
import sys
from datetime import datetime, timezone
from zoneinfo import ZoneInfo

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import calendario as CAL  # noqa: E402
import cierre_necesario as CN  # noqa: E402  (saldo de créditos)

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SCL = ZoneInfo("America/Santiago")
MARCA = os.path.join(ROOT, "data", "registro", "corridas_diarias.csv")
COLS = ["fecha", "hora", "estado", "evento", "run_id", "partidos_betano", "props_motor", "filas_registradas_hoy",
        "eventos_odds_api_12h", "saldo_creditos", "detalle", "alertas_cobertura"]
COMPLETAS = ("ok", "sin_partidos")
COBERTURA = os.path.join(ROOT, "data", "operacion", "cobertura_diaria.csv")
COB_COLS = ["fecha", "hora", "run_id", "calidad", "cartelera", "empezados_antes", "capturables", "en_betano", "registrados",
            "con_referencia", "sin_captura"]
HORA_DIARIA = (16, 45)


def ahora():
    s = os.environ.get("SIMULAR_AHORA")
    d = datetime.fromisoformat(s) if s else datetime.now(timezone.utc)
    return (d if d.tzinfo else d.replace(tzinfo=SCL)).astimezone(SCL)


def leer_marcas(ruta=MARCA):
    return list(csv.DictReader(open(ruta, encoding="utf-8"))) if os.path.exists(ruta) else []


def completa_hoy(marcas, fecha):
    return any(m["fecha"] == fecha and m["estado"] in COMPLETAS for m in marcas)


def puede_reintentar(marcas, fecha, t, maximo=4, espera=20):
    """(sí/no, motivo). Evita gastar en bucle cuando una corrida queda incompleta."""
    prev = [m for m in marcas if m["fecha"] == fecha and m["estado"] == "incompleta"]
    if len(prev) >= maximo:
        return False, f"{len(prev)} intentos incompletos hoy (máximo {maximo})"
    if prev:
        ult = datetime.fromisoformat(f"{fecha}T{prev[-1]['hora']}").replace(tzinfo=SCL)
        if (t - ult).total_seconds() < espera * 60:
            return False, f"último intento a las {prev[-1]['hora']}: se espera {espera} min"
    return True, ""


def evaluar_cobertura(fecha, t, cartelera, betano, registro, ref):
    """Compara la cartelera de ESPN con lo capturado. Solo informa; no cambia el estado."""
    def eq(x):
        return frozenset((a or "").lower().replace("la clippers", "los angeles clippers") for a in x)
    dia = CAL.de_jornada(cartelera, fecha)
    bet = {eq((e.get("homeTeam"), e.get("awayTeam"))) for e in betano.get("partidos") or []}
    reg = {eq(r["partido"].split(" - ")) for r in registro if _fecha_local(r.get("registrado")) == fecha}
    con = {eq((p.get("home_team"), p.get("away_team"))) for p in ref.get("partidos") or [] if p and p.get("bookmakers")}
    if not dia:
        return None
    emp = [p for p in dia if CAL.iso(p["inicio"]) <= t]
    falta = [p for p in dia if eq((p["local"], p["visita"])) not in reg]
    tarde = t.hour * 60 + t.minute > HORA_DIARIA[0] * 60 + HORA_DIARIA[1] + 60 or t.hour < 6
    calidad = "completa" if not falta else "parcial"
    if emp and tarde:
        calidad += "_tardia"
    return {"calidad": calidad, "cartelera": len(dia), "empezados_antes": len(emp), "capturables": len(dia) - len(emp),
            "en_betano": sum(eq((p["local"], p["visita"])) in bet for p in dia), "registrados": len(dia) - len(falta),
            "con_referencia": sum(eq((p["local"], p["visita"])) in con for p in dia),
            "sin_captura": "; ".join(f"{p['visita']} @ {p['local']}" for p in falta)}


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
    if correr and not forzar:
        ok, porque = puede_reintentar(leer_marcas(), fecha, t, int(os.environ.get("MAX_INTENTOS") or 4), int(os.environ.get("ESPERA_MIN") or 20))
        if not ok:
            correr = False
            lineas.append(f"Reintento en pausa: {porque}")
    if correr and saldo is not None and saldo < minimo:
        print(f"::warning::Cupo de The Odds API agotado ({saldo} < {minimo}): se corre SIN referencia externa (modo parcial).")
    if saldo is None:
        print("::warning::No hay saldo de créditos verificable; se corre igual (la API rechazará si no hay crédito).")
    elif saldo < aviso:
        print(f"::warning::Créditos bajos: {saldo}. El cupo gratuito se reinicia el día 1.")
    lineas.append(f"Decisión: {'CORRER' if correr else 'SALTAR (sin consultas externas)'}")
    resumen_paso("Corrida diaria: control previo", lineas)
    salida(correr="true" if correr else "false", fecha=fecha)


def _fecha_local(iso):
    try:
        d = datetime.fromisoformat(str(iso).replace("Z", "+00:00"))
    except ValueError:
        return None
    return (d if d.tzinfo else d.replace(tzinfo=SCL)).astimezone(SCL).date().isoformat()


def _reutilizable(ruta, clave, t, minutos=60):
    d = _json(ruta)
    try:
        g = datetime.fromisoformat(str(d[clave]))
    except (KeyError, ValueError):
        return False
    return bool(d.get("partidos")) and 0 <= (t - g).total_seconds() <= minutos * 60


def reutilizar():
    """En un reintento no se vuelve a pagar lo que ya se bajó hace menos de 60 min (Betano y The Odds API)."""
    t = ahora()
    b = _reutilizable(os.path.join(ROOT, "data", "ultimo_nba.json"), "generado", t)
    r = b and _reutilizable(os.path.join(ROOT, "data", "referencia", "ultimo_nba_props.json"), "descargado", t)
    if os.environ.get("FORZAR") == "1":
        b = r = False
    print(f"Reutilizar descargas de este día: Betano {'sí' if b else 'no'} · referencia {'sí' if r else 'no'}")
    salida(betano="true" if b else "false", referencia="true" if r else "false")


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
    if os.environ.get("PASOS_FALLIDOS"):
        estado, detalle = "incompleta", "; ".join(x for x in (f"falló: {os.environ['PASOS_FALLIDOS'].strip()}", detalle) if x)
    # Cobertura de props por partido (desde el 21/12/2026): solo avisa; un error aquí nunca detiene la corrida.
    n_alertas = ""
    try:
        import cobertura_props as COB  # noqa: E402
        filas_cob, alertas = COB.calcular(betano, motor, registro, ref, fecha)
        COB.guardar(filas_cob, alertas, t, escribir=not os.environ.get("SIMULAR_AHORA"))
        n_alertas = len(alertas)
    except Exception as e:  # noqa: BLE001
        print(f"::warning::No se pudo calcular la cobertura de props: {e}")
    cob = evaluar_cobertura(fecha, t, CAL.leer(), betano, registro, ref) if _fecha_local(betano.get("generado")) == fecha else None
    if cob and estado == "ok":  # el estado no cambia (contrato con otros proyectos); el detalle dice la verdad
        detalle = (f"cobertura {cob['calidad']}: cartelera {cob['cartelera']}, registrados {cob['registrados']}, "
                   f"ya empezados {cob['empezados_antes']}, con referencia {cob['con_referencia']}")
    if cob and not os.environ.get("SIMULAR_AHORA"):
        os.makedirs(os.path.dirname(COBERTURA), exist_ok=True)
        nuevo_c = not os.path.exists(COBERTURA)
        with open(COBERTURA, "a", newline="", encoding="utf-8") as f:
            w = csv.DictWriter(f, fieldnames=COB_COLS)
            if nuevo_c:
                w.writeheader()
            w.writerow({"fecha": fecha, "hora": f"{t:%H:%M:%S}", "run_id": os.environ.get("RUN_ID", ""), **cob})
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
    if cob and cob["calidad"] != "completa":
        print(f"::warning::Cobertura {cob['calidad']}: {cob['registrados']} de {cob['cartelera']} partidos. Sin captura: {cob['sin_captura']}")
    if estado == "incompleta":
        print(f"::error::Corrida diaria incompleta: {detalle}")
        sys.exit(1)


if __name__ == "__main__":
    {"chequear": chequear, "cerrar": cerrar, "reutilizar": reutilizar}[sys.argv[1]]()
