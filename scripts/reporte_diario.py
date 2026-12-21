"""Reporte diario determinista del Prop Lab (reemplaza los cálculos que la tarea hacía a mano).

  python scripts/reporte_diario.py            -> data/registro/reporte.json y reporte.md
  MONTO_CLP=10000 (por defecto)               -> monto SIMULADO por fila para mostrar pesos

Solo lee props.csv y la base de ESPN. No usa red ni créditos. Todo es resultado simulado a importe fijo:
no son apuestas reales. Para cada cohorte informa denominadores (qué quedó fuera y por qué), separa la
probabilidad externa observada de la estimada y muestra la sensibilidad al mejor día y al mejor partido.
"""
import csv
import json
import os
import random
import sys
from collections import Counter, defaultdict
from datetime import datetime

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import estados as EST  # noqa: E402
import reglas as RG  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CSV = os.path.join(ROOT, "data", "registro", "props.csv")
STATS = os.path.join(ROOT, "data", "estadisticas", "jugadores_partidos.csv")
OUT_DIR = os.path.join(ROOT, "data", "registro")
MONTO = int(os.environ.get("MONTO_CLP") or 10000)
B_REPS = 2000


def f(x):
    try:
        return float(x)
    except (TypeError, ValueError):
        return None


def una_por_jugador(xs):
    """Misma regla que resumen.json: una fila por (día, jugador, estadística), la de más puntos
    (empates: la primera en el archivo), con 3+ casas y puntos > 0."""
    mejor = {}
    for r in xs:
        if r["puntos"] == "" or int(r["casas"] or 0) < 3:
            continue
        k = (r["fecha_et"], r["jugador"], r["stat"])
        if k not in mejor or float(r["puntos"]) > float(mejor[k]["puntos"]):
            mejor[k] = r
    return [r for r in mejor.values() if float(r["puntos"]) >= 0.0001]


def una_por_partido(xs):
    return list({(r["fecha_et"], r["partido"]): r for r in sorted(xs, key=lambda r: float(r["puntos"] or 0))}.values())


def metricas(xs, semilla=7):
    liq = [r for r in xs if r["resultado"] in ("ganada", "perdida")]
    n = len(liq)
    out = {"n": n}
    if not n:
        return out
    g = [float(r["ganancia"]) for r in liq]
    w = [r["resultado"] == "ganada" for r in liq]
    pj = [f(r["prob_justa"]) for r in liq]
    imp = [1 / float(r["cuota"]) for r in liq]
    u = sum(g)
    out.update({"ganadas": sum(w), "pct": round(100 * sum(w) / n, 1), "unidades": round(u, 2), "roi": round(100 * u / n, 1),
                "neto_clp": round(u * MONTO), "apostado_clp": n * MONTO, "recuperado_clp": round((u + n) * MONTO),
                "implicita_media": round(100 * sum(imp) / n, 1),
                "brier_betano": round(sum((p - y) ** 2 for p, y in zip(imp, w)) / n, 4)})
    con = [(p, y) for p, y in zip(pj, w) if p is not None]
    if con:
        out["suma_p"] = round(sum(p for p, _ in con), 2)
        out["prob_justa_media"] = round(100 * out["suma_p"] / len(con), 1)
        out["brier_mercado_sin_margen"] = round(sum((p - y) ** 2 for p, y in con) / len(con), 4)
        # misma comparación sobre LAS MISMAS filas (las que tienen precio justo)
        mis = [(1 / float(r["cuota"]), r["resultado"] == "ganada") for r in liq if f(r["prob_justa"]) is not None]
        out["brier_betano_mismas_filas"] = round(sum((p - y) ** 2 for p, y in mis) / len(mis), 4)
        out["n_con_precio_justo"] = len(con)
    # sensibilidad: mejor día y mejor partido
    por_dia, por_partido = defaultdict(float), defaultdict(float)
    nd, npart = Counter(), Counter()
    for r, x in zip(liq, g):
        por_dia[r["fecha_et"]] += x
        nd[r["fecha_et"]] += 1
        k = r["fecha_et"] + " " + r["partido"]
        por_partido[k] += x
        npart[k] += 1
    bd = max(por_dia, key=por_dia.get)
    bp = max(por_partido, key=por_partido.get)
    out["mejor_dia"] = {"fecha": bd, "unidades": round(por_dia[bd], 2), "neto_clp": round(por_dia[bd] * MONTO)}
    out["sin_mejor_dia"] = {"n": n - nd[bd], "unidades": round(u - por_dia[bd], 2), "neto_clp": round((u - por_dia[bd]) * MONTO)}
    out["mejor_partido"] = {"partido": bp, "unidades": round(por_partido[bp], 2), "neto_clp": round(por_partido[bp] * MONTO)}
    out["sin_mejor_partido"] = {"n": n - npart[bp], "unidades": round(u - por_partido[bp], 2), "neto_clp": round((u - por_partido[bp]) * MONTO)}
    out["dias"] = len(por_dia)
    out["partidos"] = len(por_partido)
    # IC 95 % del ROI con bootstrap agrupado por partido (semilla fija: resultado reproducible)
    if len(por_partido) >= 3:
        claves = list(por_partido)
        rnd = random.Random(semilla)
        sims = []
        for _ in range(B_REPS):
            s = [claves[rnd.randrange(len(claves))] for _ in claves]
            sims.append(sum(por_partido[k] for k in s) / sum(npart[k] for k in s))
        sims.sort()
        lo, hi = sims[int(0.025 * B_REPS)], sims[int(0.975 * B_REPS) - 1]
        out["ic95_roi_por_partido"] = [round(100 * lo, 1), round(100 * hi, 1)]
        out["ic95_neto_clp"] = [round(lo * n * MONTO), round(hi * n * MONTO)]
    # CLV
    clv = [f(r.get("clv")) for r in liq if r.get("clv") not in (None, "")]
    out["clv"] = {"n": len(clv), "cobertura_pct": round(100 * len(clv) / n, 1),
                  "medio": round(sum(clv) / len(clv), 2) if clv else None}
    # Desde el 21/12/2026: CLV del cierre v2 (cuota tomada 5–30 min antes del inicio, hora registrada) aparte del
    # histórico (ventana de 150 min, sin hora). No se mezclan al juzgar.
    v2 = [r for r in liq if r.get("cierre_metodo") == "cierre-v2-2026-12-21" and r.get("clv") not in (None, "")]
    mins = sorted(f(r.get("cierre_min_antes")) for r in v2 if r.get("cierre_min_antes") not in (None, ""))
    out["clv_v2"] = {"n": len(v2), "cobertura_pct": round(100 * len(v2) / n, 1),
                     "medio": round(sum(f(r["clv"]) for r in v2) / len(v2), 2) if v2 else None,
                     "min_antes_mediana": mins[len(mins) // 2] if mins else None,
                     "objetivo_15_30": sum(1 for r in v2 if r.get("cierre_calidad") == "objetivo")}
    return out


def cohorte(nombre, candidatas, idx):
    """Métricas + denominador: cuántas candidatas quedaron fuera y por qué estado."""
    est = Counter(EST.derivado(r, idx)[0] for r in candidatas)
    por_ref = defaultdict(list)
    for r in candidatas:
        por_ref[RG.ref_tipo(r["casas"], r.get("casas_dos"))].append(r)
    return {"cohorte": nombre, "candidatas": len(candidatas), "estados": dict(est),
            "fuera_del_denominador": {k: v for k, v in est.items() if k != "liquidada"},
            "todas": metricas(candidatas),
            "por_referencia": {k: metricas(v) for k, v in sorted(por_ref.items())}}


def construir(filas=None, idx=None):
    filas = filas if filas is not None else list(csv.DictReader(open(CSV, encoding="utf-8")))
    idx = idx or EST.IndiceESPN(STATS)
    v2 = [r for r in filas if r.get("reglas") == RG.VERSION_REGLAS]
    con_ref = [r for r in v2 if r["puntos"] != ""]
    est_todas = Counter(EST.derivado(r, idx)[0] for r in filas)
    est_v2 = Counter(EST.derivado(r, idx)[0] for r in v2)
    cohortes = [
        cohorte("v2: todas", v2, idx),
        cohorte("v2: con precio justo", con_ref, idx),
        cohorte("v2: Valor", [r for r in v2 if r["clase"] == "valor"], idx),
        cohorte("v2: Buena", [r for r in v2 if r["clase"] == "buena"], idx),
        cohorte("v2: Limpia", [r for r in v2 if r["clase"] == "limpia"], idx),
        cohorte("v2: Buena/Limpia, una por partido", una_por_partido([r for r in v2 if r["clase"] in ("buena", "limpia")]), idx),
        cohorte("v2: una por jugador y estadística, ventaja +", una_por_jugador(v2), idx),
        cohorte("v2: extremo bajo > 0", [r for r in v2 if f(r.get("puntos_bajo")) is not None and f(r["puntos_bajo"]) > 0], idx),
    ]
    ultimo = max((r["fecha_et"] for r in filas if r["resultado"]), default=None)
    return {
        "generado": datetime.now(RG.CHILE).isoformat(timespec="minutes"),
        "aviso": "Resultados SIMULADOS a importe fijo por fila. No son apuestas reales ni recomendaciones.",
        "monto_simulado_clp": MONTO, "version_reglas": RG.VERSION_REGLAS, "version_liquidacion": EST.VERSION_LIQ,
        "registro": {"filas": len(filas), "estados": dict(est_todas), "v2_filas": len(v2), "v2_estados": dict(est_v2),
                     "ultimo_dia_con_resultados": ultimo},
        "cohortes": cohortes,
    }


def clp(x):
    return ("+" if x > 0 else "−" if x < 0 else "") + "$" + f"{abs(x):,.0f}".replace(",", ".")


def markdown(rep):
    L = [f"# Reporte Prop Lab — {rep['generado']}", "", f"_{rep['aviso']}_ Monto simulado: {clp(rep['monto_simulado_clp']).lstrip('+')} por fila.", "",
         f"Registro: {rep['registro']['filas']} filas; estados {rep['registro']['estados']}. v2: {rep['registro']['v2_estados']}.", "",
         "| Cohorte | Ref. externa | n liq. | Acierto | Neto simulado | ROI | IC 95 % (partido) | Sin mejor día | Sin mejor partido | Brier mercado sin margen / Betano (mismas filas) | CLV n (cob.) | Fuera del denominador |",
         "|---|---|---|---|---|---|---|---|---|---|---|---|"]
    for c in rep["cohortes"]:
        for etiqueta, m in [("todas", c["todas"])] + list(c["por_referencia"].items()):
            if not m.get("n"):
                L.append(f"| {c['cohorte']} | {etiqueta} | 0 | – | – | – | – | – | – | – | – | {c['fuera_del_denominador'] if etiqueta == 'todas' else ''} |")
                continue
            ic = m.get("ic95_roi_por_partido")
            L.append(f"| {c['cohorte']} | {etiqueta} | {m['n']} | {m['pct']} % | {clp(m['neto_clp'])} | {m['roi']} % | "
                     f"{f'{ic[0]} % a {ic[1]} %' if ic else '–'} | {clp(m['sin_mejor_dia']['neto_clp'])} (sin {m['mejor_dia']['fecha']}) | "
                     f"{clp(m['sin_mejor_partido']['neto_clp'])} | {m.get('brier_mercado_sin_margen', '–')} / {m.get('brier_betano_mismas_filas', '–')} | "
                     f"{m['clv']['n']} ({m['clv']['cobertura_pct']} %) | {c['fuera_del_denominador'] if etiqueta == 'todas' else ''} |")
    L += ["", "Ref. externa: «observada» = 2+ casas con los dos lados; «estimada» = el lado que falta se reconstruye con un margen supuesto. "
          "La cuota de Betano es siempre la capturada al registrar; no se verificó si se podía tomar a ese precio."]
    return "\n".join(L) + "\n"


def escribir(rep):
    os.makedirs(OUT_DIR, exist_ok=True)
    with open(os.path.join(OUT_DIR, "reporte.json"), "w", encoding="utf-8") as fh:
        json.dump(rep, fh, ensure_ascii=False, indent=1)
    with open(os.path.join(OUT_DIR, "reporte.md"), "w", encoding="utf-8") as fh:
        fh.write(markdown(rep))


if __name__ == "__main__":
    r = construir()
    escribir(r)
    print(markdown(r))
