"""¿Hace falta una captura de cierre ahora? Compuerta sin red ni créditos.

Desde el 21/12/2026 ("cierre v2"):
- La FRECUENCIA de revisión (cron cada 5 min en GitHub Actions, hora America/Santiago) es distinta de la
  VENTANA EFECTIVA de captura. Un partido se elige solo si su inicio está entre COMPUERTA_MIN y COMPUERTA_MAX
  minutos desde ahora (por defecto 10 a 30), para que la cuota quede tomada ~15–30 min antes del inicio aunque
  Apify tarde unos minutos. Lo que se registre como cierre lo decide después `registro.py cierre` con la hora
  REAL de captura (objetivo 15–30 min; aceptable 5–30; fuera de eso no se guarda como cierre).
- Un partido se intenta UNA sola vez (data/registro/cierres_log.csv): no se gasta dos veces por el mismo partido.
- Solo partidos con al menos una prop Valor/Buena/Limpia de hoy sin resultado y sin cierre.
- Reserva de créditos: con el último saldo conocido de The Odds API (data/referencia/**), solo pide referencia si
  después quedan al menos RESERVA (20). Desde el 22/12/2026 pide solo los mercados con selección (1 crédito cada
  uno) y, si no hay cupo, el partido igual se cierra con la cuota de Betano, sin CLV.
- Interruptor: .github/cierre_automatico = "activo" o "pausado" (FORZAR=1 lo ignora; solo para pruebas manuales).

Salidas: imprime el detalle; escribe necesario/partidos/creditos en $GITHUB_OUTPUT, un resumen en
$GITHUB_STEP_SUMMARY y la lista de partidos objetivo en $CIERRE_OBJETIVO (JSON). SIMULAR_AHORA=<ISO> simula la hora.
"""
import csv
import glob
import json
import os
import sys
from datetime import datetime, timedelta, timezone
from zoneinfo import ZoneInfo

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import reglas as RG  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
# Mercado principal de The Odds API de cada estadística (desde el 22/12/2026 el cierre pide solo los que tienen selección)
MERCADO = {"pts": "player_points", "reb": "player_rebounds", "ast": "player_assists", "triples": "player_threes",
           "rob": "player_steals", "tap": "player_blocks"}
CSV = os.path.join(ROOT, "data", "registro", "props.csv")
LOG = os.path.join(ROOT, "data", "registro", "cierres_log.csv")
INTERRUPTOR = os.path.join(ROOT, ".github", "cierre_automatico")
SCL = ZoneInfo("America/Santiago")


def _env_int(nombre, defecto):
    try:
        return int(os.environ.get(nombre) or defecto)
    except ValueError:
        return defecto


def _ini(r):
    try:
        return datetime.fromisoformat(r["inicio"].replace("Z", "+00:00"))
    except (KeyError, ValueError, AttributeError):
        return None


def pendientes(filas, ahora, ventana_min):
    """(Método anterior al 21/12, se conserva por compatibilidad y pruebas.) Props recomendables sin cierre
    cuyo partido empieza dentro de ventana_min minutos."""
    lim = ahora + timedelta(minutes=ventana_min)
    out = []
    for r in filas:
        if r.get("clase") not in RG.RECOMENDABLES or r.get("resultado") or r.get("cuota_cierre"):
            continue
        ini = _ini(r)
        if ini and ahora < ini <= lim:
            out.append(r)
    return out


def ya_intentados(log_filas):
    return {(r["partido"], r["inicio"]) for r in log_filas}


def objetivo(filas, ahora, desde_min, hasta_min, intentados=frozenset()):
    """Partidos (partido, inicio) con props recomendables sin resultado ni cierre, cuyo inicio cae en
    [ahora + desde_min, ahora + hasta_min] y que no se intentaron antes. Devuelve lista ordenada por inicio."""
    lo, hi = ahora + timedelta(minutes=desde_min), ahora + timedelta(minutes=hasta_min)
    out = {}
    for r in filas:
        if r.get("clase") not in RG.RECOMENDABLES or r.get("resultado") or r.get("cuota_cierre"):
            continue
        ini = _ini(r)
        if not ini or not (lo <= ini <= hi):
            continue
        k = (r["partido"], r["inicio"])
        if k in intentados:
            continue
        o = out.setdefault(k, {"partido": r["partido"], "inicio": r["inicio"], "props_recomendables": 0,
                               "min_al_inicio": round((ini - ahora).total_seconds() / 60, 1)})
        o["props_recomendables"] += 1
        if r.get("stat") in MERCADO:
            o["mercados"] = sorted(set(o.get("mercados", [])) | {MERCADO[r["stat"]]})
    return sorted(out.values(), key=lambda x: x["inicio"])


def saldo_creditos(root=ROOT):
    """Último saldo conocido de The Odds API (archivo más reciente por fecha y hora en data/referencia)."""
    mejor = None
    for p in glob.glob(os.path.join(root, "data", "referencia", "20*", "*.json")):
        clave = (os.path.basename(os.path.dirname(p)), os.path.basename(p)[:4])
        try:
            c = (json.load(open(p, encoding="utf-8")).get("credito") or {}).get("restantes")
            c = int(c)
        except (ValueError, TypeError, OSError, json.JSONDecodeError):
            continue
        if mejor is None or clave > mejor[0]:
            mejor = (clave, c, p)
    return (mejor[1], os.path.relpath(mejor[2], root)) if mejor else (None, None)


def asignar_referencia(objs, saldo, reserva):
    """Desde el 22/12/2026: sin cupo de The Odds API el partido igual se cierra con la cuota de Betano (sin CLV).
    Marca en cada objetivo si se pide referencia; el costo es 1 crédito por mercado con selección."""
    libre = max(0, (saldo or 0) - reserva)
    for o in objs:
        costo = len(o.get("mercados") or MERCADO)
        o["con_referencia"] = libre >= costo
        o["creditos"] = costo if o["con_referencia"] else 0
        libre -= o["creditos"]
    return objs


def recortar_por_credito(objs, saldo, por_partido, reserva):
    """Se queda con los primeros partidos que caben dejando la reserva. saldo None -> ninguno."""
    if saldo is None:
        return []
    cabe = max(0, (saldo - reserva) // por_partido)
    return objs[:cabe]


def estado_interruptor(ruta=INTERRUPTOR):
    try:
        return open(ruta, encoding="utf-8").read().strip().split()[0].lower()
    except (OSError, IndexError):
        return "pausado"  # sin archivo: no se captura nada (más seguro)


def leer_csv(ruta):
    return list(csv.DictReader(open(ruta, encoding="utf-8"))) if os.path.exists(ruta) else []


def main():
    desde = _env_int("COMPUERTA_MIN", 10)
    hasta = _env_int("COMPUERTA_MAX", 30)
    reserva = _env_int("RESERVA", 20)
    sim = os.environ.get("SIMULAR_AHORA")
    ahora = datetime.fromisoformat(sim) if sim else datetime.now(timezone.utc)
    if ahora.tzinfo is None:
        ahora = ahora.replace(tzinfo=SCL)
    if os.environ.get("VENTANA_MIN"):
        print("(VENTANA_MIN ya no se usa desde el 21/12/2026: la compuerta es "
              f"{desde}–{hasta} min y la ventana efectiva la valida registro.py)")
    inter = estado_interruptor()
    forzar = os.environ.get("FORZAR") == "1"
    filas = leer_csv(CSV)
    intentados = ya_intentados(leer_csv(LOG))
    objs = objetivo(filas, ahora, desde, hasta, intentados)
    saldo, fuente = saldo_creditos()
    elegidos = asignar_referencia(objs, saldo, reserva)
    motivo = ""
    if inter != "activo" and not forzar:
        elegidos, motivo = [], f"interruptor .github/cierre_automatico = {inter}"
    elif any(not o["con_referencia"] for o in elegidos):
        motivo = f"sin cupo de The Odds API (reserva {reserva}): cierre solo con Betano, sin CLV, en parte o todo"
    necesario = bool(elegidos)
    gasto = sum(o["creditos"] for o in elegidos)
    hora_scl = ahora.astimezone(SCL).strftime("%Y-%m-%d %H:%M:%S %Z")
    lineas = [f"Hora: {hora_scl}{' (SIMULADA)' if sim else ''} · compuerta {desde}–{hasta} min · interruptor: {inter}",
              f"Partidos candidatos: {len(objs)} · elegidos: {len(elegidos)} · ya intentados (log): {len(intentados)}",
              f"Saldo The Odds API: {saldo} ({fuente}) · gasto previsto: ~{gasto} · reserva: {reserva}"]
    for o in objs:
        ini_scl = datetime.fromisoformat(o["inicio"].replace("Z", "+00:00")).astimezone(SCL).strftime("%H:%M")
        marca = "ELEGIDO" if o in elegidos else "omitido"
        lineas.append(f"  - {marca}: {o['partido']} · inicio {ini_scl} Chile · faltan {o['min_al_inicio']} min · "
                      f"{o['props_recomendables']} props recomendables · {o['creditos']} créditos")
    if motivo:
        lineas.append(f"Motivo: {motivo}")
    lineas.append(f"Cierre necesario: {'true' if necesario else 'false'}")
    print("\n".join(lineas))
    if motivo and objs:
        print(f"::warning::Cierre omitido o parcial: {motivo}")
    ruta_obj = os.environ.get("CIERRE_OBJETIVO")
    if ruta_obj:
        with open(ruta_obj, "w", encoding="utf-8") as f:
            json.dump({"generado": ahora.isoformat(), "simulado": bool(sim), "compuerta": [desde, hasta],
                       "partidos": elegidos, "saldo": saldo, "gasto_previsto": gasto}, f, ensure_ascii=False, indent=1)
    if os.environ.get("GITHUB_OUTPUT"):
        with open(os.environ["GITHUB_OUTPUT"], "a") as fh:
            fh.write(f"necesario={'true' if necesario else 'false'}\npartidos={len(elegidos)}\ncreditos={gasto}\n")
            fh.write(f"referencia={'true' if any(o['con_referencia'] for o in elegidos) else 'false'}\n")
            # Betano: se pide solo el partido objetivo (+1 por si la búsqueda trae un partido virtual homónimo)
            fh.write(f"busqueda={','.join(o['partido'] for o in elegidos)}\nmax_eventos={len(elegidos) + 1}\n")
    if os.environ.get("GITHUB_STEP_SUMMARY"):
        with open(os.environ["GITHUB_STEP_SUMMARY"], "a", encoding="utf-8") as fh:
            fh.write("### Compuerta de cierre\n\n```\n" + "\n".join(lineas) + "\n```\n")


if __name__ == "__main__":
    main()
