"""Quitar el margen de una casa (devig) para obtener la probabilidad justa.

Versión 2 (11/12/2026, auditoría): método de potencia en vez del proporcional.
El proporcional (io / (io + iu)) reparte el margen en partes iguales y deja los resultados poco
probables (escaleras "más" de cuota alta) con más probabilidad de la real: sesgo favorito–longshot.
El de potencia busca k tal que io**k + iu**k = 1 y carga más margen sobre el lado poco probable.

Cuando la casa publica solo el "más" (escaleras alternativas), se supone que el mercado completo
tiene el mismo margen M que las líneas de esa casa con los dos lados (mínimo MARGEN_UN_LADO), se
reconstruye el "menos" implícito como (1 + M) - io y se aplica el mismo método de potencia.
"""

METODO = "potencia-v2"
MARGEN_UN_LADO = 0.08


def potencia(io, iu):
    """io, iu: probabilidades implícitas (1/cuota) de los dos lados. Devuelve la prob. justa del primero."""
    if io <= 0 or iu <= 0:
        return None
    if io >= 1:
        return 0.99
    if io + iu <= 1:  # sin margen (o arbitraje): proporcional
        return io / (io + iu)
    lo, hi = 1.0, 50.0
    for _ in range(80):
        k = (lo + hi) / 2
        if io ** k + iu ** k > 1:
            lo = k
        else:
            hi = k
    return io ** ((lo + hi) / 2)


def un_lado(io, margen):
    """Solo se conoce el "más" (io). Se reconstruye el "menos" con el margen supuesto del mercado."""
    m = max(margen or 0, MARGEN_UN_LADO)
    iu = (1 + m) - io
    if iu <= 0.01:
        return min(0.97, io / (1 + m))
    return potencia(io, iu)


def proporcional(io, iu):
    """Método anterior (v1), solo para comparar."""
    return io / (io + iu)


# ---------- Referencia de The Odds API -> probabilidades justas por casa ----------
import re
import unicodedata
from collections import defaultdict

MERCADOS_REF = {
    "player_points": "pts", "player_rebounds": "reb", "player_assists": "ast",
    "player_points_rebounds_assists": "pra", "player_rebounds_assists": "ra",
    "player_points_rebounds": "pr", "player_points_assists": "pa", "player_threes": "triples",
    "player_points_alternate": "pts", "player_rebounds_alternate": "reb", "player_assists_alternate": "ast",
    "player_steals": "rob", "player_blocks": "tap", "player_threes_alternate": "triples",
    "player_steals_alternate": "rob", "player_blocks_alternate": "tap",
}
# Casas "sharp": si están, su precio pesa más en el promedio.
SHARP = {"pinnacle": 3.0, "betonlineag": 1.0, "lowvig": 2.0}


def norm(nombre):
    s = unicodedata.normalize("NFKD", nombre or "").encode("ascii", "ignore").decode().lower()
    s = re.sub(r"[.'`-]", " ", s)
    s = re.sub(r"\b(jr|sr|ii|iii|iv|v)\b", " ", s)
    return " ".join(s.split())


def construir_ref(rj, metodo=METODO):
    """Devuelve (ref, lineas_mercado).
    ref[(jugador_norm, stat, linea)] = [(casa, prob_justa_del_mas), ...]; casa con "*" = solo publicó el "más".
    lineas_mercado[(jugador_norm, stat)] = líneas principales (dos lados) de cada casa."""
    ref = defaultdict(list)
    lineas_mercado = defaultdict(list)
    for p in rj.get("partidos", []):
        for b in p.get("bookmakers", []):
            pares = defaultdict(dict)
            for m in b.get("markets", []):
                stat = MERCADOS_REF.get(m["key"])
                if not stat:
                    continue
                for o in m["outcomes"]:
                    if o.get("point") is None:
                        continue
                    pares[(norm(o.get("description")), stat, float(o["point"]))].setdefault(o["name"].lower(), o["price"])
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
            margen = {}
            for (jug, stat, pt), lados in pares.items():
                if "over" in lados and "under" in lados:
                    margen[(jug, stat)] = max(margen.get((jug, stat), 0), 1 / lados["over"] + 1 / lados["under"] - 1)
            for (jug, stat, pt), lados in pares.items():
                if "over" in lados and "under" in lados:
                    io, iu = 1 / lados["over"], 1 / lados["under"]
                    pj = proporcional(io, iu) if metodo == "proporcional" else potencia(io, iu)
                    ref[(jug, stat, pt)].append((b["key"], pj))
                elif "over" in lados:
                    io = 1 / lados["over"]
                    mg = max(margen.get((jug, stat), 0), MARGEN_UN_LADO)
                    pj = min(0.97, io / (1 + mg)) if metodo == "proporcional" else un_lado(io, mg)
                    ref[(jug, stat, pt)].append((b["key"] + "*", pj))
    return ref, lineas_mercado


def precio_justo(ref, jugador, stat, linea, lado):
    """Promedio ponderado (las casas sharp pesan más) y extremo bajo (la casa más pesimista para ese lado).
    Devuelve (prob_justa, prob_baja, casas)."""
    xs = ref.get((norm(jugador), stat, float(linea)))
    if not xs:
        return None, None, []
    pesos = [SHARP.get(c.rstrip("*"), 1.0) for c, _ in xs]
    p_mas = sum(w * p for w, (_, p) in zip(pesos, xs)) / sum(pesos)
    lado_p = [p if lado == "mas" else 1 - p for _, p in xs]
    pj = p_mas if lado == "mas" else 1 - p_mas
    baja = min(lado_p) if len(xs) >= 2 else None
    return pj, baja, [c for c, _ in xs]
