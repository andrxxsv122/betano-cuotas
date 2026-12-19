"""Comprobaciones de integridad del Prop Lab (desde el 19/12/2026). Sale con código 1 si algo falla.

  python scripts/verificar.py [ref_git_base]     (por defecto HEAD)

1. Registro intacto: toda fila de la versión base sigue existiendo y sus columnas de pronóstico no cambiaron;
   las filas que ya tenían resultado conservan resultado, valor real y ganancia.
2. Sin claves duplicadas (fecha, jugador, estadística, línea, lado).
3. Motor coherente: la clase y las alarmas guardadas en data/motor/ultimo.json son las de scripts/reglas.py.
4. Registro = motor: las filas nuevas (no presentes en la versión base) tienen la misma clase que el motor.
No usa red.
"""
import csv
import io
import json
import os
import subprocess
import sys
from datetime import datetime

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import estados as EST  # noqa: E402
import reglas as RG  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CSV_REL = "data/registro/props.csv"
MOTOR = os.path.join(ROOT, "data", "motor", "ultimo.json")
CLAVE = ("fecha_et", "jugador", "stat", "linea", "lado")
PRONOSTICO = ("registrado", "partido", "inicio", "equipo", "tipo", "cuota", "prob_justa", "puntos", "ev", "casas",
              "casas_dos", "prob_modelo", "puntos_modelo", "L10", "temporada", "min5", "alarmas", "clase",
              "prob_baja", "puntos_bajo", "metodo", "reglas")
RESULTADO = ("resultado", "valor_real", "ganancia")


def filas_de(texto):
    return list(csv.DictReader(io.StringIO(texto)))


def base_git(ref):
    try:
        return subprocess.run(["git", "-C", ROOT, "show", f"{ref}:{CSV_REL}"], capture_output=True, text=True, check=True).stdout
    except Exception as e:  # noqa: BLE001
        print(f"(sin versión base en git: {e}; se omite la comprobación 1)")
        return None


def comprobar_registro(base, actual):
    errores = []
    ind = {tuple(r[k] for k in CLAVE): r for r in actual}
    if len(ind) != len(actual):
        errores.append(f"claves duplicadas en el registro: {len(actual) - len(ind)}")
    if base is not None:
        for r in base:
            k = tuple(r[c] for c in CLAVE)
            a = ind.get(k)
            if a is None:
                errores.append(f"fila desaparecida: {k}")
                continue
            for c in PRONOSTICO:
                if c in r and r[c] != a.get(c, ""):
                    errores.append(f"pronóstico modificado {k} [{c}]: {r[c]!r} -> {a.get(c)!r}")
            if r["resultado"]:
                for c in RESULTADO:
                    if r[c] != a.get(c, ""):
                        errores.append(f"resultado modificado {k} [{c}]: {r[c]!r} -> {a.get(c)!r}")
    return errores


def comprobar_motor(actual, claves_base=None):
    errores = []
    if not os.path.exists(MOTOR):
        return errores
    m = json.load(open(MOTOR, encoding="utf-8"))
    props = m.get("props", [])
    if props and "clase" not in props[0]:
        print("(motor anterior al 19/12: sin clase guardada; se omiten 3 y 4)")
        return errores
    hoy = datetime.fromisoformat(m["generado"]).date()
    for p in props:
        al, cl = RG.evaluar(p, hoy)
        if cl != p.get("clase") or al != p.get("alarmas"):
            errores.append(f"motor incoherente: {p['jugador']} {p['stat']} {p['linea']} {p['lado']}: {p.get('clase')} vs {cl}")
    idx = {(EST.norm(p["jugador"]), p["stat"], float(p["linea"]), p["lado"], p["inicio"]): p for p in props}
    for r in actual:
        if claves_base is None or tuple(r[c] for c in CLAVE) in claves_base:
            continue  # solo filas nuevas respecto de la versión base (las de esta corrida)
        p = idx.get((EST.norm(r["jugador"]), r["stat"], float(r["linea"]), r["lado"], r["inicio"]))
        if p and p.get("clase") != r["clase"]:
            errores.append(f"registro ≠ motor: {r['jugador']} {r['stat']} {r['linea']} {r['lado']}: {r['clase']} vs {p.get('clase')}")
    return errores


def main():
    ref = sys.argv[1] if len(sys.argv) > 1 else "HEAD"
    actual = filas_de(open(os.path.join(ROOT, CSV_REL), encoding="utf-8").read())
    texto_base = base_git(ref)
    base = filas_de(texto_base) if texto_base else None
    claves_base = {tuple(r[c] for c in CLAVE) for r in base} if base is not None else None
    errores = comprobar_registro(base, actual) + comprobar_motor(actual, claves_base)
    print(f"Filas: {len(actual)} (base {len(base) if base is not None else '—'}); errores: {len(errores)}")
    for e in errores[:50]:
        print(" -", e)
    sys.exit(1 if errores else 0)


if __name__ == "__main__":
    main()
