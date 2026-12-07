"""Funciones comunes del Prop Lab Fútbol: nombres, lectura de Betano, liquidación y modelo propio."""
import csv
import difflib
import json
import math
import os
import re
import unicodedata
from collections import defaultdict
from datetime import date, datetime, timedelta

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
EST = os.path.join(ROOT, "data", "estadisticas_futbol")

# ---------------------------------------------------------------- nombres
RUIDO = {"fc", "cf", "afc", "sc", "rc", "cd", "ac", "as", "ssc", "us", "sd", "ud", "rcd", "club", "de", "del",
         "la", "el", "cp", "sl", "ca", "fk", "sk", "jk", "if", "bk", "calcio", "osc", "aj", "sco", "vfl", "vfb",
         "tsg", "1", "04", "07", "1907", "1899", "hotspur", "albion", "and", "hove", "balompie",
         "rj", "sp", "mg", "rs", "ba", "pr", "72"}
ALIAS = {"inter milan": "internazionale", "inter": "internazionale", "psg": "paris saint germain",
         "paris saint germain": "paris saint germain", "bayern munchen": "bayern munich",
         "fc bayern munchen": "bayern munich", "borussia monchengladbach": "monchengladbach",
         "sporting cp": "sporting", "sporting clube de portugal": "sporting", "atletico madrid": "atletico madrid",
         "wolverhampton wanderers": "wolverhampton", "nottingham forest": "nottingham forest",
         "tottenham hotspur": "tottenham", "brighton hove albion": "brighton", "brighton and hove albion": "brighton",
         "west ham united": "west ham", "newcastle united": "newcastle", "leeds united": "leeds"}


def norm(s):
    s = unicodedata.normalize("NFKD", str(s or "")).encode("ascii", "ignore").decode().lower()
    return re.sub(r"[^a-z0-9 ]", " ", s).strip()


def tokens_equipo(s):
    n = norm(s)
    n = " ".join(n.split())
    n = ALIAS.get(n, n)
    t = [w for w in n.split() if w not in RUIDO]
    return t or norm(s).split()


def sim_equipo(a, b):
    ta, tb = tokens_equipo(a), tokens_equipo(b)
    inter = len(set(ta) & set(tb))
    r = difflib.SequenceMatcher(None, " ".join(ta), " ".join(tb)).ratio()
    full = difflib.SequenceMatcher(None, " ".join(ta), " ".join(tb)).ratio() if inter else \
        difflib.SequenceMatcher(None, norm(a), norm(b)).ratio()
    # Manchester City vs Manchester United: los tokens "ruido" desempatan con el nombre completo
    return inter + r + 0.6 * (full - 0.5)


def sim_jugador(a, b):
    """Parecido de nombres de jugador. Menos de 1.6 = no es el mismo jugador.

    Solo da 1.6+ si coincide el apellido (último token, o algún token largo en común)
    o si los nombres completos son casi iguales (ratio >= 0.85)."""
    na, nb = norm(a), norm(b)
    if not na or not nb:
        return 0.0
    if na == nb:
        return 3.0
    pa, pb = na.split(), nb.split()
    r = difflib.SequenceMatcher(None, na, nb).ratio()
    if r >= 0.85:
        return 2.0 + r
    if sorted(pa) == sorted(pb):  # Heung-Min Son / Son Heung-Min
        return 2.5
    # tokens en común que no sean el nombre de pila (Matheus Nunes ≠ Matheus Cunha)
    ra = set(pa[1:]) if len(pa) > 1 else set(pa)
    rb = set(pb[1:]) if len(pb) > 1 else set(pb)
    comunes = {t for t in ra & rb if len(t) >= 4}
    if pa[-1] == pb[-1] and len(pa[-1]) >= 3:
        s = 1.6 + r
        if pa[0][:1] == pb[0][:1]:
            s += 0.3
        return s
    if comunes:
        return 1.6 + r * 0.5
    # apellido compuesto (Mason-Clark vs Jardell Mason-Clark ya entra arriba); resto: no
    return r


# ---------------------------------------------------------------- ESPN
def f(x):
    try:
        return float(x)
    except (TypeError, ValueError):
        return None


def cargar_espn():
    jug, eq = [], []
    pj, pe = os.path.join(EST, "jugadores_partidos.csv"), os.path.join(EST, "equipos_partidos.csv")
    if os.path.exists(pj):
        jug = list(csv.DictReader(open(pj, encoding="utf-8")))
    if os.path.exists(pe):
        eq = list(csv.DictReader(open(pe, encoding="utf-8")))
    return jug, eq


def minutos(r):
    """Minutos aproximados a partir de titular/entrada/salida (90 por defecto)."""
    ent = 0 if r["titular"] == "1" else f(r["min_entrada"])
    if ent is None:
        ent = 70  # suplente sin minuto: supuesto conservador
    sal = f(r["min_salida"]) or 93
    return max(1.0, min(97.0, sal) - ent)


# ---------------------------------------------------------------- Betano
LIGAS_EXCLUIR = re.compile(r"esports|srl|u19|u21|u23|battle|virtual|women|femen", re.I)

PROP_JUGADOR = {  # tipo Betano -> (columna ESPN, nombre)
    "PLST": ("al_arco", "Remates al arco"),
    "PALS": ("remates", "Remates"),
    "1000679": ("faltas_com", "Faltas cometidas"),
    "1000678": ("faltas_rec", "Faltas recibidas"),
    "1000115": ("atajadas", "Atajadas"),
    "PTRC": ("tarjeta", "Recibe tarjeta"),
}
# Mercados de equipo/partido con Más/Menos: tipo -> (estadística, quién)
OU_EQUIPO = {
    "CNOU": ("corners", "total"), "XOF2": ("corners", "local"), "YOF2": ("corners", "visita"),
    "TCOU": ("tarjetas", "total"), "HCOU": ("tarjetas", "local"), "ACOU": ("tarjetas", "visita"),
    "X002": ("al_arco", "total"), "X133": ("al_arco", "local"), "X134": ("al_arco", "visita"),
    "4159": ("remates", "total"), "4160": ("remates", "local"), "4161": ("remates", "visita"),
    "4629": ("faltas", "total"), "X135": ("faltas", "local"), "X136": ("faltas", "visita"),
    "HCTG": ("goles", "total"), "HGTO": ("goles", "local"), "OUHG": ("goles", "local"), "OUAG": ("goles", "visita"),
}
NOMBRE_ESTAD = {"corners": "Córners", "tarjetas": "Tarjetas", "al_arco": "Remates al arco", "remates": "Remates",
                "faltas": "Faltas", "goles": "Goles"}


def linea_mas(line):
    m = re.match(r"(\d+)\+", str(line or ""))
    return int(m.group(1)) if m else None


def leer_props(p):
    """Devuelve lista de dicts con cada selección relevante de un partido de Betano."""
    out = []
    local, visita = p.get("homeTeam"), p.get("awayTeam")
    for m in p.get("markets", []) or []:
        t = m.get("type")
        if t in PROP_JUGADOR:
            col, nom = PROP_JUGADOR[t]
            for s in m.get("selections", []) or []:
                pl = s.get("player")
                if not pl or not s.get("price"):
                    continue
                if t == "PTRC":
                    n = 1
                else:
                    n = linea_mas(s.get("line") or s.get("name"))
                if n is None:
                    continue
                equipo = None
                mm = re.search(r"\(([^)]+)\)\s*$", s.get("name") or "")
                if mm:
                    equipo = mm.group(1)
                out.append({"clase": "jugador", "tipo": t, "mercado": nom, "col": col, "jugador": pl,
                            "equipo_txt": equipo, "team_id": s.get("teamId"), "lado": "Más", "n": n,
                            "linea": n - 0.5, "cuota": float(s["price"]),
                            "ult5": s.get("lastGamesStats")})
        elif t in OU_EQUIPO:
            est, quien = OU_EQUIPO[t]
            # En mercados con nombre de equipo, verificar a quién corresponde
            if quien in ("local", "visita"):
                nombre = m.get("name") or ""
                if local and norm(local) in norm(nombre):
                    quien = "local"
                elif visita and norm(visita) in norm(nombre):
                    quien = "visita"
            lados = defaultdict(dict)
            for s in m.get("selections", []) or []:
                nm = s.get("name") or ""
                h = s.get("handicap")
                if h is None or not s.get("price"):
                    continue
                lado = "Más" if nm.lower().startswith("over") else "Menos" if nm.lower().startswith("under") else None
                if lado:
                    lados[float(h)][lado] = float(s["price"])
            for h, d in lados.items():
                for lado, c in d.items():
                    otro = d.get("Menos" if lado == "Más" else "Más")
                    out.append({"clase": "equipo", "tipo": t, "mercado": f"{NOMBRE_ESTAD[est]} {quien}",
                                "col": est, "quien": quien, "lado": lado, "linea": h, "cuota": c,
                                "cuota_otro": otro})
    return out


def prob_sin_margen(c, c_otro):
    if not c_otro:
        return None
    a, b = 1 / c, 1 / c_otro
    return a / (a + b)


# ---------------------------------------------------------------- modelo
def nb_cola(mu, k, n):
    """P(X >= n) con binomial negativa de media mu y forma k (k grande = Poisson)."""
    if n <= 0:
        return 1.0
    if mu <= 0:
        return 0.0
    if k is None or k > 500:
        p0, acc, term = 0.0, 0.0, math.exp(-mu)
        for i in range(n):
            acc += term
            term *= mu / (i + 1)
        return max(0.0, 1 - acc)
    p = k / (k + mu)
    acc = 0.0
    term = p ** k
    for i in range(n):
        acc += term
        term *= (i + k) / (i + 1) * (1 - p)
    return max(0.0, 1 - acc)
