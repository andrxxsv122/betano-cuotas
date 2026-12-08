"""Motor Prop Lab: cruza props de Betano con estadísticas (ESPN) y precio justo (The Odds API).

Entradas:
  data/ultimo_nba.json                     props de Betano (modo completo)
  data/referencia/ultimo_nba_props.json    FanDuel, DraftKings... (The Odds API)
  data/estadisticas/jugadores_partidos.csv una fila por jugador y partido (ESPN)
Salida:
  data/motor/ultimo.json y ultimo.md (y copia con hora en data/motor/AAAA-MM-DD/)

Para cada prop (jugador, estadística, línea, lado):
  - aciertos en los últimos 5, 10 y 15 partidos jugados y en la temporada
  - piso (mínimo de los últimos 10) y minutos promedio de los últimos 5
  - probabilidad justa: promedio de las casas de referencia sin margen en la MISMA línea
  - ventaja = probabilidad justa x cuota Betano - 1
"""
import csv
import json
import os
import re
import unicodedata
from collections import defaultdict
from datetime import datetime, timezone, timedelta

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CHILE = timezone(timedelta(hours=-3))
BETANO = os.path.join(ROOT, "data", "ultimo_nba.json")
REF = os.path.join(ROOT, "data", "referencia", "ultimo_nba_props.json")
STATS = os.path.join(ROOT, "data", "estadisticas", "jugadores_partidos.csv")
LESIONES = os.path.join(ROOT, "data", "lesiones", "ultimo.json")
BACKTEST = os.path.join(ROOT, "data", "backtest", "resultado.json")
# Historial de Betano por mercado (scripts/backtest.py): ROI de apostar siempre a ese mercado y lado.
HIST = {}
if os.path.exists(BACKTEST):
    _bt = json.load(open(BACKTEST, encoding="utf-8"))
    for k, v in _bt.get("por_mercado_lado", {}).items():
        HIST[k] = v
    for k, v in _bt.get("por_mercado_lado_tipo", {}).items():
        HIST[k] = v
    for k, v in _bt.get("linea_0.5", {}).items():
        HIST[k + "|0.5"] = v
    HIST["cuota_3.50+"] = _bt.get("por_cuota", {}).get("3.50+", {})


def historial(stat, lado, linea, cuota, tipo):
    h = HIST.get(f"{stat}|{lado}|0.5") if linea == 0.5 else None
    t = "ou" if tipo == "mas/menos" else "escalera"
    g = HIST.get(f"{stat}|{lado}|{t}") or {}
    h = h or (g if g.get("n", 0) >= 100 else None)
    if not h and t == "escalera":
        h = HIST.get(f"{stat}|{lado}")
    if cuota >= 3.5 and HIST.get("cuota_3.50+", {}).get("n"):
        c = HIST["cuota_3.50+"]
        if not h or c["roi"] < h.get("roi", 0):
            h = c
    if not h or not h.get("n"):
        return None
    return {"roi": h["roi"], "n": h["n"], "pct": h["pct"], "impl": h["impl"],
            "caro": h["n"] >= 200 and h["roi"] <= -15}
OUT = os.path.join(ROOT, "data", "motor")

# Mercado de Betano -> estadística
MERCADOS_BETANO = {
    "total points": "pts", "total rebounds": "reb", "total assists": "ast",
    "total points, rebounds and assists": "pra", "total rebounds and assists": "ra",
    "total points and rebounds": "pr", "total points and assists": "pa",
    "total three point shots scored": "triples", "total steals": "rob", "total blocks": "tap",
}
# Mercado de The Odds API -> estadística
MERCADOS_REF = {
    "player_points": "pts", "player_rebounds": "reb", "player_assists": "ast",
    "player_points_rebounds_assists": "pra", "player_rebounds_assists": "ra",
    "player_points_rebounds": "pr", "player_points_assists": "pa", "player_threes": "triples",
    "player_points_alternate": "pts", "player_rebounds_alternate": "reb", "player_assists_alternate": "ast",
    "player_steals": "rob", "player_blocks": "tap", "player_threes_alternate": "triples",
    "player_steals_alternate": "rob", "player_blocks_alternate": "tap",
}
NOMBRE_STAT = {"pts": "Puntos", "reb": "Rebotes", "ast": "Asistencias", "pra": "P+R+A",
               "ra": "Reb+Ast", "pr": "Pts+Reb", "pa": "Pts+Ast", "triples": "Triples", "rob": "Robos", "tap": "Tapones"}


def norm(nombre):
    s = unicodedata.normalize("NFKD", nombre or "").encode("ascii", "ignore").decode().lower()
    s = re.sub(r"[.'`-]", " ", s)
    s = re.sub(r"\b(jr|sr|ii|iii|iv|v)\b", " ", s)
    return " ".join(s.split())


def valor(fila, stat):
    g = lambda k: float(fila[k]) if fila.get(k) not in (None, "") else None  # noqa: E731
    p, r, a = g("pts"), g("reb"), g("ast")
    if stat in ("pts", "reb", "ast", "triples", "pra", "rob", "tap"):
        return g(stat)
    if None in (p, r, a):
        return None
    return {"ra": r + a, "pr": p + r, "pa": p + a}[stat]


# ---------- Estadísticas ----------
juegos = defaultdict(list)  # jugador normalizado -> filas ordenadas por fecha
with open(STATS, encoding="utf-8") as f:
    for fila in csv.DictReader(f):
        if fila["no_jugo"] == "1":
            continue
        juegos[norm(fila["jugador"])].append(fila)
for k in juegos:
    juegos[k].sort(key=lambda x: x["fecha"])


ABBR = {"ATL": "Atlanta Hawks", "BOS": "Boston Celtics", "BKN": "Brooklyn Nets", "CHA": "Charlotte Hornets",
        "CHI": "Chicago Bulls", "CLE": "Cleveland Cavaliers", "DAL": "Dallas Mavericks", "DEN": "Denver Nuggets",
        "DET": "Detroit Pistons", "GS": "Golden State Warriors", "HOU": "Houston Rockets", "IND": "Indiana Pacers",
        "LAC": "Los Angeles Clippers", "LAL": "Los Angeles Lakers", "MEM": "Memphis Grizzlies", "MIA": "Miami Heat",
        "MIL": "Milwaukee Bucks", "MIN": "Minnesota Timberwolves", "NO": "New Orleans Pelicans", "NY": "New York Knicks",
        "OKC": "Oklahoma City Thunder", "ORL": "Orlando Magic", "PHI": "Philadelphia 76ers", "PHX": "Phoenix Suns",
        "POR": "Portland Trail Blazers", "SAC": "Sacramento Kings", "SA": "San Antonio Spurs", "TOR": "Toronto Raptors",
        "UTAH": "Utah Jazz", "WSH": "Washington Wizards"}
NOMBRE_A_ABBR = {v.lower(): k for k, v in ABBR.items()}


def rival_de(partido, equipo):
    lados = [x.strip().lower() for x in (partido or "").split(" - ")]
    abbrs = [NOMBRE_A_ABBR.get(x) for x in lados]
    otros = [a for a in abbrs if a and a != equipo]
    return otros[0] if otros else None


def resumen_stats(jugador, stat, linea, lado, partido=None):
    filas = juegos.get(norm(jugador))
    if not filas:
        return None
    vals = [v for v in (valor(x, stat) for x in filas) if v is not None]
    if not vals:
        return None

    def tasa(xs):
        if not xs:
            return None
        ok = sum(1 for v in xs if (v > linea if lado == "mas" else v < linea))
        return f"{ok}/{len(xs)}"

    ult = vals[::-1]
    mins = [float(x["min"]) for x in filas[-5:] if x["min"]]
    rival = rival_de(partido, filas[-1]["equipo"])
    vs = [int(valor(x, stat)) for x in filas if rival and x["rival"] == rival and valor(x, stat) is not None]
    return {
        "rival_hoy": rival, "vs_rival": vs,
        "L5": tasa(ult[:5]), "L10": tasa(ult[:10]), "L15": tasa(ult[:15]), "temporada": tasa(vals),
        "ultimos3": [int(v) for v in ult[:3]],
        "ult10": [int(v) for v in ult[:10]],
        "rivales10": [x["rival"] for x in filas[::-1][:10]],
        "piso10": int(min(ult[:10])), "prom10": round(sum(ult[:10]) / len(ult[:10]), 1),
        "min5": round(sum(mins) / len(mins), 1) if mins else None,
        "equipo": filas[-1]["equipo"], "ultimo_partido": filas[-1]["fecha"],
        "partidos": len(vals),
    }


# ---------- Modelo propio (Poisson) para robos, tapones y triples ----------
# Tasa por minuto del jugador en la temporada, suavizada hacia la tasa de la liga (peso: 300 minutos),
# por los minutos esperados (mitad L5, mitad temporada). Sirve cuando no hay precio de referencia
# y como segunda opinión. EN PRUEBA: no está validado.
import math
PESO_PRIOR = 300.0
tot_min, tot_stat = 0.0, defaultdict(float)
for filas_j in juegos.values():
    for x in filas_j:
        if x["min"]:
            tot_min += float(x["min"])
            for k in ("rob", "tap", "triples"):
                tot_stat[k] += float(x[k] or 0)
TASA_LIGA = {k: tot_stat[k] / tot_min for k in tot_stat} if tot_min else {}


def prob_modelo(jugador, stat, linea, lado):
    if stat not in ("rob", "tap", "triples"):
        return None
    filas_j = [x for x in juegos.get(norm(jugador), []) if x["min"]]
    if len(filas_j) < 5:
        return None
    mins = [float(x["min"]) for x in filas_j]
    tasa = (sum(float(x[stat] or 0) for x in filas_j) + TASA_LIGA[stat] * PESO_PRIOR) / (sum(mins) + PESO_PRIOR)
    min_esp = 0.5 * (sum(mins[-5:]) / len(mins[-5:])) + 0.5 * (sum(mins) / len(mins))
    lam = tasa * min_esp
    k = int(math.floor(linea))  # P(X <= k)
    cdf = sum(math.exp(-lam) * lam ** i / math.factorial(i) for i in range(k + 1))
    return round(1 - cdf if lado == "mas" else cdf, 3)


# ---------- Lesiones (ESPN) ----------
lesiones = {}  # jugador normalizado -> estado
bajas_equipo = defaultdict(list)  # equipo -> [jugadores Out]
if os.path.exists(LESIONES):
    lj = json.load(open(LESIONES, encoding="utf-8"))
    for eq, lista in lj.get("equipos", {}).items():
        for x in lista:
            lesiones[norm(x.get("jugador"))] = x.get("estado") or "?"
            if (x.get("estado") or "").lower() in ("out", "doubtful"):
                bajas_equipo[eq].append(x.get("jugador"))
# partidos por equipo (para saber si una baja es "nueva": jugó en alguno de los últimos 3 del equipo)
partidos_equipo = defaultdict(set)
min_por_jug_fecha = {}
with open(STATS, encoding="utf-8") as f:
    for fila in csv.DictReader(f):
        partidos_equipo[fila["equipo"]].add(fila["fecha"])
        if fila["no_jugo"] != "1" and fila["min"]:
            min_por_jug_fecha[(norm(fila["jugador"]), fila["fecha"])] = float(fila["min"])


def bajas_nuevas(equipo, jugador):
    ult3 = sorted(partidos_equipo.get(equipo, []))[-3:]
    out = []
    for b in bajas_equipo.get(equipo, []):
        if norm(b) == norm(jugador):
            continue
        mins = [min_por_jug_fecha.get((norm(b), f)) for f in ult3]
        mins = [m for m in mins if m]
        if mins and max(mins) >= 20:
            out.append(f"{b} ({int(max(mins))} min)")
    return out


# ---------- Referencia (precio justo) ----------
ref = defaultdict(list)  # (jugador, stat, linea) -> [(casa, p_mas_justa)]
ref_info = {}
lineas_mercado = defaultdict(list)  # (jug, stat) -> líneas principales (dos lados) de cada casa
MARGEN_UN_LADO = 0.08  # margen mínimo supuesto cuando la casa solo publica el "más" (escaleras alternativas)
if os.path.exists(REF):
    rj = json.load(open(REF, encoding="utf-8"))
    ref_info = {"descargado": rj.get("descargado"), "credito": rj.get("credito")}
    for p in rj.get("partidos", []):
        for b in p.get("bookmakers", []):
            pares = defaultdict(dict)  # (jug, stat, linea) -> {"over": cuota, "under": cuota}
            for m in b.get("markets", []):
                stat = MERCADOS_REF.get(m["key"])
                if not stat:
                    continue
                for o in m["outcomes"]:
                    if o.get("point") is None:
                        continue
                    # si la línea ya vino con los dos lados en el mercado principal, no se mezcla con la alternativa
                    pares[(norm(o.get("description")), stat, float(o["point"]))].setdefault(o["name"].lower(), o["price"])
            # línea principal de la casa (mercado no alternativo con los dos lados)
            for m in b.get("markets", []):
                stat = MERCADOS_REF.get(m["key"])
                if not stat or m["key"].endswith("_alternate"):
                    continue
                lados_m = defaultdict(set)
                for o in m["outcomes"]:
                    if o.get("point") is not None:
                        lados_m[(norm(o.get("description")), float(o["point"]))].add(o["name"].lower())
                for (jug, pt), ls in lados_m.items():
                    if len(ls) == 2:
                        lineas_mercado[(jug, stat)].append(pt)
            # margen de la casa en sus líneas con los dos lados, por jugador y estadística
            margen = {}
            for (jug, stat, pt), lados in pares.items():
                if "over" in lados and "under" in lados:
                    margen[(jug, stat)] = max(margen.get((jug, stat), 0), 1 / lados["over"] + 1 / lados["under"] - 1)
            for (jug, stat, pt), lados in pares.items():
                if "over" in lados and "under" in lados:
                    io, iu = 1 / lados["over"], 1 / lados["under"]
                    ref[(jug, stat, pt)].append((b["key"], io / (io + iu)))
                elif "over" in lados:  # solo el "más": se descuenta un margen estimado
                    mg = max(margen.get((jug, stat), 0), MARGEN_UN_LADO)
                    ref[(jug, stat, pt)].append((b["key"] + "*", min(0.97, (1 / lados["over"]) / (1 + mg))))


def precio_justo(jugador, stat, linea, lado):
    xs = ref.get((norm(jugador), stat, float(linea)))
    if not xs:
        return None, []
    p_mas = sum(p for _, p in xs) / len(xs)
    return (p_mas if lado == "mas" else 1 - p_mas), [c for c, _ in xs]


# ---------- Props de Betano ----------
bj = json.load(open(BETANO, encoding="utf-8"))
props = {}
for ev in bj.get("partidos", []):
    partido = ev.get("name")
    inicio = ev.get("startTime")
    for m in ev.get("markets") or []:
        nombre = (m.get("name") or "").lower()
        if any(x in nombre for x in ("quarter", "half", "h2h", "top ", "first", "attempted")):
            continue
        base = re.sub(r"\s*\[.*\]$", "", nombre).strip()
        stat = MERCADOS_BETANO.get(base)
        if not stat:
            continue
        for s in m.get("selections") or []:
            jug = s.get("player")
            if not jug or not s.get("price"):
                continue
            col = (s.get("column") or "").lower()
            if col in ("over", "under"):
                linea, lado, tipo = float(s.get("handicap") or s.get("line")), ("mas" if col == "over" else "menos"), "mas/menos"
            else:
                mt = re.match(r"^(\d+)\+$", str(s.get("line") or s.get("name") or ""))
                if not mt:
                    continue
                linea, lado, tipo = int(mt.group(1)) - 0.5, "mas", "escalera"
            clave = (norm(jug), stat, linea, lado)
            # si la misma línea aparece en escalera y en más/menos, nos quedamos con la mejor cuota
            if clave not in props or s["price"] > props[clave]["cuota"]:
                props[clave] = {"partido": partido, "inicio": inicio, "jugador": jug, "stat": stat,
                                "linea": linea, "lado": lado, "tipo": tipo, "cuota": s["price"]}

# Precio de Betano sin margen (solo líneas con los dos lados), como dato de apoyo
for (jn, stat, linea, lado), p in props.items():
    otro = props.get((jn, stat, linea, "menos" if lado == "mas" else "mas"))
    if otro and p["tipo"] == "mas/menos" and otro["tipo"] == "mas/menos":
        a, b = 1 / p["cuota"], 1 / otro["cuota"]
        p["betano_justa"] = round(a / (a + b), 3)
        p["margen_betano"] = round(a + b - 1, 3)

filas = []
for p in props.values():
    pj, casas = precio_justo(p["jugador"], p["stat"], p["linea"], p["lado"])
    st = resumen_stats(p["jugador"], p["stat"], p["linea"], p["lado"], p["partido"])
    p["prob_justa"] = round(pj, 3) if pj is not None else None
    p["casas_ref"] = casas
    p["casas_dos"] = sum(1 for c in casas if not c.endswith("*"))  # casas con los dos lados publicados
    p["ventaja"] = round(pj * p["cuota"] - 1, 3) if pj is not None else None
    # puntos de probabilidad sobre lo que paga Betano (regla del proyecto: "valor" con 6-8 puntos)
    p["puntos"] = round((pj - 1 / p["cuota"]) * 100, 1) if pj is not None else None
    p["stats"] = st
    p["lesion"] = lesiones.get(norm(p["jugador"]))
    p["historial_betano"] = historial(p["stat"], p["lado"], p["linea"], p["cuota"], p["tipo"])
    p["linea_mercado"] = None
    lm = lineas_mercado.get((norm(p["jugador"]), p["stat"]))
    if p["tipo"] == "mas/menos" and lm and len(lm) >= 3:
        med = sorted(lm)[len(lm) // 2] if len(lm) % 2 else (sorted(lm)[len(lm) // 2 - 1] + sorted(lm)[len(lm) // 2]) / 2
        dif = round(p["linea"] - med, 1)
        if abs(dif) >= 0.5:
            # a favor: "más" con la línea de Betano más baja que el mercado, o "menos" con la línea más alta
            p["linea_mercado"] = {"mediana": med, "casas": len(lm), "dif": dif,
                                  "a_favor": (dif < 0 and p["lado"] == "mas") or (dif > 0 and p["lado"] == "menos")}
    pm = prob_modelo(p["jugador"], p["stat"], p["linea"], p["lado"])
    p["prob_modelo"] = pm
    p["puntos_modelo"] = round((pm - 1 / p["cuota"]) * 100, 1) if pm is not None else None
    p["bajas_nuevas"] = bajas_nuevas(st["equipo"], p["jugador"]) if st else []
    filas.append(p)

filas.sort(key=lambda x: (x["ventaja"] is None, -(x["ventaja"] or 0)))
ahora = datetime.now(CHILE)
salida = {"generado": ahora.isoformat(), "betano_generado": bj.get("generado"),
          "lesiones_generado": (json.load(open(LESIONES, encoding="utf-8")).get("generado") if os.path.exists(LESIONES) else None),
          "referencia": ref_info, "props": filas,
          "resumen": {"props": len(filas), "con_referencia": sum(1 for x in filas if x["ventaja"] is not None),
                      "con_stats": sum(1 for x in filas if x["stats"])}}


def fmt(x):
    st = x["stats"] or {}
    lado = "Más" if x["lado"] == "mas" else "Menos"
    ref_txt = (f"{x['prob_justa']*100:.0f}% · {x['puntos']:+.1f} pts · EV {x['ventaja']*100:+.1f}% ({len(x['casas_ref'])} casas)"
               if x["ventaja"] is not None else "sin referencia")
    return (f"| {x['jugador']} | {NOMBRE_STAT[x['stat']]} {lado} {x['linea']} | {x['cuota']} | {ref_txt} | "
            f"{st.get('L5','-')} · {st.get('L10','-')} · {st.get('L15','-')} · {st.get('temporada','-')} | "
            f"{st.get('ultimos3','-')} | {st.get('piso10','-')} | {st.get('min5','-')} |")


cab = ("| Jugador | Prop | Cuota | Prob. justa · ventaja | L5 · L10 · L15 · temp. | Últ. 3 | Piso 10 | Min L5 |\n"
       "|---|---|---|---|---|---|---|---|")
con = [x for x in filas if x["ventaja"] is not None]
md = [f"# Motor Prop Lab — {ahora.strftime('%d/%m/%Y %H:%M')} (Chile)",
      f"Betano: {bj.get('generado')} · Referencia: {ref_info.get('descargado')} · "
      f"Props: {salida['resumen']['props']} · con referencia: {len(con)}", "",
      "## Ventaja positiva con 3 o más casas de referencia", cab]
md += [fmt(x) for x in con if x["ventaja"] > 0 and len(x["casas_ref"]) >= 3]
md += ["", "## Ventaja positiva con 1-2 casas (poco confiable)", cab]
md += [fmt(x) for x in con if x["ventaja"] > 0 and len(x["casas_ref"]) < 3]
md += ["", "## Peores precios (ventaja más negativa)", cab]
md += [fmt(x) for x in sorted(con, key=lambda x: x["ventaja"])[:10]]

os.makedirs(os.path.join(OUT, ahora.strftime("%Y-%m-%d")), exist_ok=True)
for base in (os.path.join(OUT, "ultimo"), os.path.join(OUT, ahora.strftime("%Y-%m-%d"), ahora.strftime("%H%M"))):
    with open(base + ".json", "w", encoding="utf-8") as f:
        json.dump(salida, f, ensure_ascii=False, indent=1)
    with open(base + ".md", "w", encoding="utf-8") as f:
        f.write("\n".join(md) + "\n")
print(json.dumps(salida["resumen"], ensure_ascii=False))
