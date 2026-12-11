"""Backtest con las cuotas de Betano guardadas en data/AAAA-MM-DD/*_nba_completo.json.

Para cada partido usa la ÚLTIMA copia tomada ANTES del inicio. Liquida con ESPN
(data/estadisticas/jugadores_partidos.csv) y calcula, usando solo partidos ANTERIORES a cada fecha:
rachas L10 y temporada, minutos y el modelo propio (Poisson) de robos, tapones y triples.
Sin precios de FanDuel/DraftKings de esos días, así que "Buena" no se puede probar aquí.
Salida: data/backtest/resultado.json y resumen por consola.
"""
import csv
import glob
import json
import math
import os
import re
import unicodedata
from collections import defaultdict
from datetime import datetime, timedelta, timezone

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CHILE = timezone(timedelta(hours=-3))
ET = timezone(timedelta(hours=-5))
MERC = {"total points": "pts", "total rebounds": "reb", "total assists": "ast",
        "total points, rebounds and assists": "pra", "total rebounds and assists": "ra",
        "total points and rebounds": "pr", "total points and assists": "pa",
        "total three point shots scored": "triples", "total steals": "rob", "total blocks": "tap"}


def norm(n):
    s = unicodedata.normalize("NFKD", n or "").encode("ascii", "ignore").decode().lower()
    s = re.sub(r"[.'`-]", " ", s)
    s = re.sub(r"\b(jr|sr|ii|iii|iv|v)\b", " ", s)
    return " ".join(s.split())


def val(f, stat):
    g = lambda k: float(f[k]) if f.get(k) not in (None, "") else None  # noqa: E731
    p, r, a = g("pts"), g("reb"), g("ast")
    if stat in ("pts", "reb", "ast", "triples", "pra", "rob", "tap"):
        return g(stat)
    if None in (p, r, a):
        return None
    return {"ra": r + a, "pr": p + r, "pa": p + a}[stat]


# ---------- ESPN ----------
por_jug = defaultdict(list)
with open(os.path.join(ROOT, "data", "estadisticas", "jugadores_partidos.csv"), encoding="utf-8") as f:
    for r in csv.DictReader(f):
        por_jug[norm(r["jugador"])].append(r)
for k in por_jug:
    por_jug[k].sort(key=lambda x: x["fecha"])
_todas = [x for xs in por_jug.values() for x in xs if x["no_jugo"] == "0" and x["min"]]
_tasa_cache = {}


def tasa_liga(fecha):
    """Tasa de liga por minuto usando SOLO partidos anteriores a la fecha (antes del 11/12/2026 usaba todos:
    pequeña fuga de datos futuros)."""
    if fecha not in _tasa_cache:
        xs = [x for x in _todas if x["fecha"] < fecha]
        m = sum(float(x["min"]) for x in xs)
        _tasa_cache[fecha] = {k: (sum(float(x[k] or 0) for x in xs) / m if m else 0.0) for k in ("rob", "tap", "triples")}
    return _tasa_cache[fecha]


def previos(jug, fecha):
    return [x for x in por_jug.get(norm(jug), []) if x["fecha"] < fecha and x["no_jugo"] == "0" and x["min"]]


def modelo(xs, stat, linea, lado, fecha):
    if stat not in ("rob", "tap", "triples") or len(xs) < 5:
        return None
    mins = [float(x["min"]) for x in xs]
    tasa = (sum(float(x[stat] or 0) for x in xs) + tasa_liga(fecha)[stat] * 300) / (sum(mins) + 300)
    lam = tasa * (0.5 * sum(mins[-5:]) / len(mins[-5:]) + 0.5 * sum(mins) / len(mins))
    cdf = sum(math.exp(-lam) * lam ** i / math.factorial(i) for i in range(int(math.floor(linea)) + 1))
    return 1 - cdf if lado == "mas" else cdf


# ---------- Betano: última copia antes del inicio ----------
copias = defaultdict(list)  # partido+inicio -> [(hora_copia, evento)]
for path in sorted(glob.glob(os.path.join(ROOT, "data", "2026-*", "*_nba_completo.json"))):
    dia, hhmm = path.split(os.sep)[-2], os.path.basename(path)[:4]
    tcopia = datetime.strptime(dia + hhmm, "%Y-%m-%d%H%M").replace(tzinfo=CHILE)
    for ev in json.load(open(path, encoding="utf-8")).get("partidos", []):
        if ev.get("startTime"):
            copias[(ev["name"], ev["startTime"])].append((tcopia, ev))

filas = []
for (nombre, inicio), lst in copias.items():
    ini = datetime.fromisoformat(inicio.replace("Z", "+00:00"))
    previas = [c for c in lst if c[0] < ini]
    if not previas:
        continue
    tcopia, ev = max(previas, key=lambda c: c[0])
    fecha = ini.astimezone(ET).date().isoformat()
    vistos = {}
    for m in ev.get("markets") or []:
        nm = (m.get("name") or "").lower()
        if any(x in nm for x in ("quarter", "half", "h2h", "top ", "first", "attempted")):
            continue
        stat = MERC.get(re.sub(r"\s*\[.*\]$", "", nm).strip())
        if not stat:
            continue
        for s in m.get("selections") or []:
            jug, cuota = s.get("player"), s.get("price")
            if not jug or not cuota:
                continue
            col = (s.get("column") or "").lower()
            if col in ("over", "under"):
                linea, lado, tipo = float(s.get("handicap") or s.get("line")), ("mas" if col == "over" else "menos"), "ou"
            else:
                mt = re.match(r"^(\d+)\+$", str(s.get("line") or s.get("name") or ""))
                if not mt:
                    continue
                linea, lado, tipo = int(mt.group(1)) - 0.5, "mas", "escalera"
            k = (norm(jug), stat, linea, lado)
            if k in vistos and vistos[k]["cuota"] >= cuota:
                continue
            vistos[k] = {"jug": jug, "stat": stat, "linea": linea, "lado": lado, "tipo": tipo, "cuota": cuota}
    for k, v in vistos.items():
        dia = [x for x in por_jug.get(k[0], []) if x["fecha"] == fecha]
        if not dia:
            continue  # partido sin datos aún o jugador no encontrado
        if dia[0]["no_jugo"] == "1":
            continue  # anulada
        real = val(dia[0], v["stat"])
        if real is None:
            continue
        xs = previos(v["jug"], fecha)
        vals = [val(x, v["stat"]) for x in xs]
        vals = [y for y in vals if y is not None]
        ok = lambda y: (y > v["linea"]) if v["lado"] == "mas" else (y < v["linea"])  # noqa: E731
        l10 = vals[-10:]
        pm = modelo(xs, v["stat"], v["linea"], v["lado"], fecha)
        gano = ok(real)
        filas.append({**v, "partido": nombre, "fecha": fecha, "real": real, "gano": gano,
                      "ganancia": v["cuota"] - 1 if gano else -1.0, "impl": 1 / v["cuota"],
                      "l10": (sum(map(ok, l10)) / len(l10)) if len(l10) >= 5 else None,
                      "temp": (sum(map(ok, vals)) / len(vals)) if len(vals) >= 8 else None,
                      "min5": (sum(float(x["min"]) for x in xs[-5:]) / len(xs[-5:])) if xs else None,
                      "pm": pm, "ptm": (pm - 1 / v["cuota"]) * 100 if pm is not None else None})


def g(xs):
    n = len(xs)
    if not n:
        return {"n": 0}
    w = sum(x["gano"] for x in xs)
    u = sum(x["ganancia"] for x in xs)
    return {"n": n, "pct": round(100 * w / n, 1), "impl": round(100 * sum(x["impl"] for x in xs) / n, 1),
            "u": round(u, 1), "roi": round(100 * u / n, 1),
            "partidos": len({x["partido"] for x in xs}), "jugadores": len({x["jug"] for x in xs})}


R = {"partidos": len({f["partido"] for f in filas}), "fechas": sorted({f["fecha"] for f in filas}), "props": len(filas)}
R["todas"] = g(filas)
R["por_mercado_lado"] = {f"{s}|{l}": g([f for f in filas if f["stat"] == s and f["lado"] == l])
                         for s in sorted({f["stat"] for f in filas}) for l in ("mas", "menos")}
R["por_mercado_lado_tipo"] = {f"{s}|{l}|{t}": g([f for f in filas if f["stat"] == s and f["lado"] == l and f["tipo"] == t])
                             for s in sorted({f["stat"] for f in filas}) for l in ("mas", "menos") for t in ("ou", "escalera")}
R["linea_0.5"] = {f"{s}|{l}": g([f for f in filas if f["stat"] == s and f["lado"] == l and f["linea"] == 0.5])
                  for s in ("rob", "tap", "triples") for l in ("mas", "menos")}
R["por_cuota"] = {n: g([f for f in filas if a <= f["cuota"] < b]) for n, a, b in
                  [("1.01-1.30", 1, 1.3), ("1.30-1.60", 1.3, 1.6), ("1.60-2.10", 1.6, 2.1), ("2.10-3.50", 2.1, 3.5), ("3.50+", 3.5, 999)]}
R["rachas_l10"] = {n: g([f for f in filas if f["l10"] is not None and a <= f["l10"] < b]) for n, a, b in
                   [("0-30%", 0, .3), ("30-50%", .3, .5), ("50-70%", .5, .7), ("70-90%", .7, .9), ("90-100%", .9, 1.01)]}
R["racha_10de10_cuota_baja"] = g([f for f in filas if f["l10"] == 1 and f["cuota"] < 1.6])
R["modelo_propio"] = {n: g([f for f in filas if f["ptm"] is not None and a <= f["ptm"] < b]) for n, a, b in
                      [("< -6", -99, -6), ("-6 a -2", -6, -2), ("-2 a 2", -2, 2), ("2 a 6", 2, 6), ("6+", 6, 99)]}
cal = []
for a in range(0, 100, 10):
    xs = [f for f in filas if f["pm"] is not None and a <= 100 * f["pm"] < a + 10]
    if xs:
        cal.append({"tramo": f"{a}-{a+10}%", "n": len(xs), "modelo": round(100 * sum(f["pm"] for f in xs) / len(xs), 1),
                    "real": round(100 * sum(f["gano"] for f in xs) / len(xs), 1),
                    "betano": round(100 * sum(f["impl"] for f in xs) / len(xs), 1)})
R["calibracion_modelo"] = cal
R["por_fecha"] = {d: g([f for f in filas if f["fecha"] == d]) for d in R["fechas"]}
R["tap_menos_0.5_por_fecha"] = {d: g([f for f in filas if f["fecha"] == d and f["stat"] == "tap" and f["lado"] == "menos" and f["linea"] == 0.5]) for d in R["fechas"]}
R["rob_mas_0.5_por_fecha"] = {d: g([f for f in filas if f["fecha"] == d and f["stat"] == "rob" and f["lado"] == "mas" and f["linea"] == 0.5]) for d in R["fechas"]}

os.makedirs(os.path.join(ROOT, "data", "backtest"), exist_ok=True)
with open(os.path.join(ROOT, "data", "backtest", "resultado.json"), "w", encoding="utf-8") as f:
    json.dump(R, f, ensure_ascii=False, indent=1)
print(json.dumps(R, ensure_ascii=False, indent=1))
