"""Estados de liquidación del registro (desde el 19/12/2026).

  pendiente      el partido del equipo todavía no está en la base de ESPN
  por_verificar  el partido está en ESPN pero el jugador no tiene fila (no se sabe si jugó)
  no_jugo        ESPN lo marca como que no jugó (didNotPlay / sin estadísticas) -> devolución
  empate         el valor real es igual a una línea entera -> devolución
  fallo_datos    el jugador tiene fila pero falta la estadística
  liquidada      ganada o perdida

Las filas antiguas NO se reescriben: su estado se deriva aquí (vista derivada) a partir de `resultado` y de
ESPN. Una "anulada" antigua sin fila en ESPN aparece como `por_verificar` en la vista, pero su `resultado`
en props.csv sigue intacto.
"""
import csv
import os
import re
import unicodedata
from collections import defaultdict

VERSION_LIQ = "liq-v3-2026-12-19"
ESTADOS = ("pendiente", "por_verificar", "no_jugo", "empate", "fallo_datos", "liquidada")


def norm(nombre):
    s = unicodedata.normalize("NFKD", nombre or "").encode("ascii", "ignore").decode().lower()
    s = re.sub(r"[.'`-]", " ", s)
    s = re.sub(r"\b(jr|sr|ii|iii|iv|v)\b", " ", s)
    return " ".join(s.split())


def valor(f, stat):
    g = lambda k: float(f[k]) if f.get(k) not in (None, "") else None  # noqa: E731
    p, r, a = g("pts"), g("reb"), g("ast")
    if stat in ("pts", "reb", "ast", "triples", "pra", "rob", "tap"):
        return g(stat)
    if None in (p, r, a):
        return None
    return {"ra": r + a, "pr": p + r, "pa": p + a}[stat]


class IndiceESPN:
    def __init__(self, ruta):
        self.box = defaultdict(list)        # (jugador, equipo) -> filas
        self.por_nombre = defaultdict(list)  # (jugador, fecha) -> filas
        self.fechas_equipo = set()           # (fecha, equipo) con partido cargado
        if os.path.exists(ruta):
            with open(ruta, encoding="utf-8") as f:
                for r in csv.DictReader(f):
                    self.box[(norm(r["jugador"]), r["equipo"])].append(r)
                    self.por_nombre[(norm(r["jugador"]), r["fecha"])].append(r)
                    self.fechas_equipo.add((r["fecha"], r["equipo"]))

    def buscar(self, jugador, equipo, fecha):
        """Devuelve (estado_busqueda, fila_espn): 'encontrada', 'sin_fila' o 'sin_partido'."""
        partido = [x for x in self.box.get((norm(jugador), equipo), []) if x["fecha"] == fecha]
        if partido:
            return "encontrada", partido[0]
        alt = self.por_nombre.get((norm(jugador), fecha), [])
        if len(alt) == 1:  # traspaso: el equipo registrado puede ser el antiguo
            return "encontrada", alt[0]
        if (fecha, equipo) in self.fechas_equipo:
            return "sin_fila", None
        return "sin_partido", None


def decidir(r, idx):
    """Estado de liquidación para una fila sin resultado. Devuelve dict con los campos a escribir
    (resultado, valor_real, ganancia, estado, motivo_estado). resultado '' = no se liquida todavía."""
    busq, fila = idx.buscar(r["jugador"], r["equipo"], r["fecha_et"])
    if busq == "sin_partido":
        return {"resultado": "", "estado": "pendiente", "motivo_estado": "partido sin datos en ESPN"}
    if busq == "sin_fila":
        return {"resultado": "", "estado": "por_verificar", "motivo_estado": "partido en ESPN sin fila del jugador"}
    if fila["no_jugo"] == "1":
        return {"resultado": "anulada", "ganancia": "0", "estado": "no_jugo", "motivo_estado": "ESPN: no jugó"}
    v = valor(fila, r["stat"])
    if v is None:
        return {"resultado": "", "estado": "fallo_datos", "motivo_estado": f"ESPN sin dato de {r['stat']}"}
    linea = float(r["linea"])
    if v == linea:
        return {"resultado": "empate", "valor_real": int(v), "ganancia": "0", "estado": "empate", "motivo_estado": "valor igual a la línea"}
    gano = v > linea if r["lado"] == "mas" else v < linea
    return {"resultado": "ganada" if gano else "perdida", "valor_real": int(v),
            "ganancia": round(float(r["cuota"]) - 1, 3) if gano else -1, "estado": "liquidada", "motivo_estado": ""}


def derivado(r, idx):
    """Estado para cualquier fila (vista derivada; no modifica la fila)."""
    if r.get("estado"):
        return r["estado"], r.get("motivo_estado", "")
    res = r.get("resultado", "")
    if res in ("ganada", "perdida"):
        return "liquidada", ""
    if res == "empate":
        return "empate", ""
    if res == "anulada":
        busq, fila = idx.buscar(r["jugador"], r["equipo"], r["fecha_et"])
        if busq == "encontrada" and fila["no_jugo"] == "1":
            return "no_jugo", "ESPN: no jugó (vista derivada)"
        if busq == "encontrada":
            return "por_verificar", "anulada antigua pero ESPN tiene estadística (revisar)"
        return "por_verificar", "anulada antigua sin fila en ESPN (vista derivada)"
    d = decidir(r, idx)
    return d["estado"], d["motivo_estado"]
