"""Auditor automático (desde el 22/12/2026). Solo lee el registro; no corrige ni gasta créditos.

Revisa ejecuciones, cobertura, cierres, liquidación, cupos, integridad, privacidad y que los dos relojes sigan vivos.
Escribe data/operacion/ESTADO.md, data/operacion/auditoria/AAAA-MM-DD.json y data/bitacora/AAAA-MM-DD.md, y mantiene UN
solo issue abierto en GitHub mientras haya problemas (lo cierra al resolverse).
"""
import csv
import json
import os
import subprocess
import sys
from collections import Counter
from datetime import datetime, timedelta, timezone

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import calendario as CAL  # noqa: E402
import cierre_necesario as CN  # noqa: E402
import corrida_diaria as CD  # noqa: E402
import despachador as DP  # noqa: E402
import presupuesto as PRE  # noqa: E402

ROOT = CAL.ROOT
OP = os.path.join(ROOT, "data", "operacion")
TITULO = "Auditor Prop Lab: hay problemas pendientes"


def revisar(t, marcas_d, marcas_t, cobertura, filas, log, cartelera, saldo, apify, relojes=None):
    """Devuelve lista de (nivel, código, texto). nivel: error | aviso | info. Función pura."""
    out, m = [], t.hour * 60 + t.minute
    # Jornada a revisar: antes de las 16:45 se audita la de ayer.
    f = (t.date() if m >= DP.DIARIA_MIN else t.date() - timedelta(days=1)).isoformat()
    dia = CAL.de_jornada(cartelera, f)
    hoy = [x for x in marcas_d if x["fecha"] == f]
    if not CD.completa_hoy(marcas_d, f):
        if m >= DP.DIARIA_MIN + 45 or m < DP.DIARIA_MIN:
            det = hoy[-1]["detalle"] if hoy else "sin ninguna ejecución"
            if dia or not cartelera:
                out.append(("error", "diaria", f"Corrida diaria del {f} sin completar: {det}"))
    c = [x for x in cobertura if x["fecha"] == f]
    if c:
        c = c[-1]
        nivel = "aviso" if c["calidad"] != "completa" else "info"
        out.append((nivel, "cobertura", f"Cobertura {f} {c['calidad']}: {c['registrados']} de {c['cartelera']} partidos registrados, "
                    f"{c['con_referencia']} con referencia, {c['empezados_antes']} ya empezados" + (f". Sin captura: {c['sin_captura']}" if c["sin_captura"] else "")))
    # Cierres: partidos con selección de esa jornada que ya empezaron
    pick, cerr = set(), set()
    for r in filas:
        if r["clase"] in CN.RG.RECOMENDABLES and CAL.jornada(r["inicio"]) == f and CN._ini(r) <= t:
            pick.add((r["partido"], r["inicio"]))
            if r.get("cuota_cierre"):
                cerr.add((r["partido"], r["inicio"]))
    if pick:
        falt = pick - cerr
        out.append(("aviso" if falt else "info", "cierres", f"Cierres {f}: {len(cerr)} de {len(pick)} partidos con selección" +
                    (f". Faltan: {', '.join(sorted(p for p, _ in falt))}" if falt else "")))
    # Liquidación: filas pendientes de partidos que empezaron hace más de 12 h (por_verificar es un estado válido)
    atras = Counter(CAL.jornada(r["inicio"]) for r in filas if not r["resultado"] and r.get("estado") in ("", "pendiente", None)
                    and CN._ini(r) and CN._ini(r) < t - timedelta(hours=12))
    if atras:
        out.append(("error", "liquidacion", "Filas sin liquidar 12 h después del partido: " + ", ".join(f"{k}: {v}" for k, v in sorted(atras.items()))))
    if m >= 570 and marcas_t and not any(x["fecha"] == t.date().isoformat() and x["tarea"] == "liquidacion" and x["estado"] == "ok" for x in marcas_t):
        out.append(("aviso", "turno_liquidacion", "Hoy no hay una liquidación automática correcta registrada"))
    dup = len(filas) - len({(r["fecha_et"], r["jugador"], r["stat"], r["linea"], r["lado"]) for r in filas})
    if dup:
        out.append(("error", "duplicados", f"{dup} claves duplicadas en el registro"))
    if saldo is None or saldo < PRE.RESERVA_REF + PRE.COSTO_REF:
        out.append(("aviso", "odds_api", f"The Odds API sin cupo útil (saldo {saldo}): modo parcial, sin referencia, hasta el día 1"))
    else:
        out.append(("info", "odds_api", f"The Odds API: {saldo} créditos"))
    if apify:
        libre = apify["limite"] - apify["usado"]
        out.append(("aviso" if libre < 0.5 else "info", "apify", f"Apify: US${apify['usado']:.2f} de US${apify['limite']:.2f}, ciclo hasta {apify['fin']}"))
    else:
        out.append(("aviso", "apify", "No se pudo leer el uso de Apify"))
    if relojes is not None:
        for nombre, n in relojes.items():
            out.append(("info" if n else "aviso", f"reloj_{nombre}", f"Reloj {nombre}: {n} disparos en 24 h" + ("" if n else " (puede estar caído o con el permiso vencido)")))
    mb = os.path.getsize(CN.CSV) / 1e6 if os.path.exists(CN.CSV) else 0
    if mb > 60:
        out.append(("aviso", "tamano", f"props.csv pesa {mb:.0f} MB; GitHub rechaza archivos de más de 100 MB"))
    return f, out


def contar_relojes(t):
    """Disparos por reloj en 24 h, leídos del nombre de la ejecución (run-name). None si no se puede leer."""
    try:
        desde = (t - timedelta(hours=24)).astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
        r = subprocess.run(["gh", "api", "--paginate", f"repos/{os.environ['GITHUB_REPOSITORY']}/actions/workflows/prop_lab_cierre_programado.yml/runs?per_page=100&created=>={desde}",
                            "--jq", ".workflow_runs[] | .event + \"|\" + .display_title + \"|\" + (.conclusion // \"\")"], capture_output=True, text=True, check=True, timeout=60)
        xs = r.stdout.splitlines()
        return {"cloudflare": sum("cloudflare" in x for x in xs), "github": sum(x.startswith("schedule|") for x in xs)}
    except (KeyError, subprocess.SubprocessError, OSError):
        return None


def comando_ok(*a):
    return subprocess.run([sys.executable, *a], cwd=ROOT, capture_output=True, text=True).returncode == 0


def md(t, f, hs):
    ic = {"error": "ERROR", "aviso": "AVISO", "info": "OK"}
    L = [f"# Estado de Prop Lab — {t:%Y-%m-%d %H:%M} (Chile)", "", f"Jornada revisada: {f}. Generado por `scripts/auditor.py`, sin intervención de Claude.", "",
         "| Nivel | Qué | Detalle |", "|---|---|---|"]
    orden = {"error": 0, "aviso": 1, "info": 2}
    return "\n".join(L + [f"| {ic[n]} | {c} | {x} |" for n, c, x in sorted(hs, key=lambda h: orden[h[0]])]) + "\n"


def bitacora(t, f, hs, filas):
    dia = [r for r in filas if CAL.jornada(r["inicio"]) == f]
    L = [md(t, f, hs), "## Selecciones de la jornada (registro de prueba, no son recomendaciones)", ""]
    pk = [r for r in dia if r["clase"] in CN.RG.RECOMENDABLES]
    L += ["| Clase | Jugador | Selección | Cuota | Puntos | Resultado | Cuota de cierre | CLV |", "|---|---|---|---|---|---|---|---|"] if pk else ["Ninguna."]
    L += [f"| {r['clase']} | {r['jugador']} | {r['lado']} {r['linea']} {r['stat']} | {r['cuota']} | {r['puntos']} | {r['resultado'] or r['estado'] or 'pendiente'} | "
          f"{r['cuota_cierre'] or 'sin cierre'} | {r['clv'] or '–'} |" for r in pk]
    L += ["", f"Filas: {len(dia)} · clases {dict(Counter(r['clase'] for r in dia))} · estados {dict(Counter(r['estado'] or 'pendiente' for r in dia))}", "",
          "Métricas acumuladas: `data/registro/reporte.md`. Sin debates ni interpretación: eso depende de Claude y es opcional.", ""]
    return "\n".join(L)


def issue(hs, texto):
    malos = sorted(f"{c}: {x}" for n, c, x in hs if n == "error")
    def gh(*a):
        return subprocess.run(["gh", *a], capture_output=True, text=True, timeout=60)
    r = gh("issue", "list", "--state", "open", "--search", f'"{TITULO}" in:title', "--json", "number,body", "--jq", ".[0] | [.number, .body] | @json")
    try:
        num, cuerpo = json.loads(r.stdout or "[null,null]")
    except ValueError:
        num, cuerpo = None, None
    firma = "<!-- " + json.dumps(malos, ensure_ascii=False) + " -->"
    if malos and not num:
        gh("issue", "create", "--title", TITULO, "--body", texto + "\n" + firma)
    elif malos and firma not in (cuerpo or ""):
        gh("issue", "edit", str(num), "--body", texto + "\n" + firma)
        gh("issue", "comment", str(num), "--body", "Cambió la lista de problemas:\n- " + "\n- ".join(malos))
    elif num and not malos:
        gh("issue", "close", str(num), "--comment", "Resuelto: la última auditoría no encontró errores.")


def main():
    t = CD.ahora()
    filas = CN.leer_csv(CN.CSV)
    f, hs = revisar(t, CD.leer_marcas(), DP.leer(), CN.leer_csv(CD.COBERTURA), filas, CN.leer_csv(CN.LOG), CAL.leer(),
                    CN.saldo_creditos()[0], PRE.uso_apify(), contar_relojes(t))
    if not comando_ok("scripts/verificar.py", "HEAD"):
        hs.append(("error", "integridad", "verificar.py encontró errores en el registro o en el motor"))
    if not comando_ok("scripts/privacidad.py", "todo"):
        hs.append(("error", "privacidad", "Hay archivos versionados con posibles datos personales o claves"))
    if not comando_ok("scripts/congelado.py"):
        hs.append(("error", "modelo", "Cambió un archivo congelado del modelo o de las reglas"))
    texto = md(t, f, hs)
    CD.resumen_paso("Auditor", texto.splitlines())
    if os.environ.get("SIMULAR_AHORA"):
        return
    for d in (os.path.join(OP, "auditoria"), os.path.join(ROOT, "data", "bitacora")):
        os.makedirs(d, exist_ok=True)
    open(os.path.join(OP, "ESTADO.md"), "w", encoding="utf-8").write(texto)
    open(os.path.join(ROOT, "data", "bitacora", f"{f}.md"), "w", encoding="utf-8").write(bitacora(t, f, hs, filas))
    with open(os.path.join(OP, "auditoria", f"{t:%Y-%m-%d}.json"), "a", encoding="utf-8") as fh:
        fh.write(json.dumps({"hora": t.isoformat(timespec="seconds"), "jornada": f, "hallazgos": hs}, ensure_ascii=False) + "\n")
    DP.marcar("auditor", "ok", t)
    if os.environ.get("GH_TOKEN"):
        issue(hs, texto)


if __name__ == "__main__":
    main()
