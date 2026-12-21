"""Cobertura de props por partido (desde el 21/12/2026). Sin red; no cambia ningún dato del motor ni del registro.

Por cada partido NBA de la foto de Betano mide cuatro niveles:
  1. mercados_jugador      mercados de Betano con selecciones de jugador (cualquier tipo)
  2. mercados_soportados   de esos, los que el motor usa (mismo mapa y exclusiones que scripts/motor.py,
                           leídos de su código fuente para no duplicarlos)
  3. props_motor           props que el motor generó para el partido
  4. registradas           filas del registro de ese partido registradas en la fecha (America/Santiago)
y además las casas de The Odds API con datos para el partido.

Alertas (solo aviso; no detienen nada):
  sin_mercados_jugador_soportados  el partido no tiene ningún mercado de jugador que el motor use
                                   (caso Milwaukee–Golden State del 20/12: 9 mercados, ninguno soportado)
  mercados_jugador_bajos           soportados < 25 % de la mediana de los demás partidos del día
  sin_registro                     el motor generó props pero no se registró ninguna (partido no en vivo)
  sin_referencia                   The Odds API no trae casas para el partido

Uso: python scripts/cobertura_props.py [ruta_betano.json]   (por defecto data/ultimo_nba.json)
Desde corrida_diaria.py cerrar se guarda en data/cobertura/AAAA-MM-DD/HHMM.json y data/cobertura/alertas.csv.
"""
import ast
import csv
import json
import os
import re
import statistics
import sys
from datetime import datetime, timezone
from zoneinfo import ZoneInfo

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SCL = ZoneInfo("America/Santiago")
DIR = os.path.join(ROOT, "data", "cobertura")
ALERTAS = os.path.join(DIR, "alertas.csv")
ALERTA_COLS = ["fecha", "hora", "partido", "inicio", "tipo", "detalle"]


def _constantes_motor():
    """Lee MERCADOS_BETANO y las palabras excluidas desde scripts/motor.py sin importarlo (el motor corre al importarse)."""
    src = open(os.path.join(ROOT, "scripts", "motor.py"), encoding="utf-8").read()
    mapa = None
    for nodo in ast.parse(src).body:
        if isinstance(nodo, ast.Assign) and any(getattr(t, "id", None) == "MERCADOS_BETANO" for t in nodo.targets):
            mapa = ast.literal_eval(nodo.value)
    m = re.search(r'if any\(x in nombre for x in (\([^)]*\))\):\s*\n\s*continue', src)
    excl = ast.literal_eval(m.group(1)) if m else ("quarter", "half", "h2h", "top ", "first", "attempted")
    return mapa or {}, excl


MAPA, EXCLUIR = _constantes_motor()


def _soportado(nombre):
    n = (nombre or "").lower()
    if any(x in n for x in EXCLUIR):
        return False
    return re.sub(r"\s*\[.*\]$", "", n).strip() in MAPA


def _fecha_local(iso):
    try:
        d = datetime.fromisoformat(str(iso).replace("Z", "+00:00"))
    except ValueError:
        return None
    return (d if d.tzinfo else d.replace(tzinfo=SCL)).astimezone(SCL).date().isoformat()


def calcular(betano, motor, registro, ref, fecha):
    props_motor = {}
    for p in motor.get("props") or []:
        props_motor[p.get("partido")] = props_motor.get(p.get("partido"), 0) + 1
    reg = {}
    for r in registro:
        if _fecha_local(r.get("registrado")) == fecha:
            reg[r["partido"]] = reg.get(r["partido"], 0) + 1
    casas = {}
    for e in ref.get("partidos") or []:
        if isinstance(e, dict) and e.get("home_team"):
            casas[(e["home_team"].lower(), e["away_team"].lower())] = len(e.get("bookmakers") or [])
    filas = []
    for ev in betano.get("partidos") or []:
        ms = ev.get("markets") or []
        jug = [m for m in ms if any(s.get("player") for s in (m.get("selections") or []))]
        sop = [m for m in jug if _soportado(m.get("name"))]
        h, a = (ev.get("homeTeam") or "").lower(), (ev.get("awayTeam") or "").lower()
        filas.append({"partido": ev.get("name"), "inicio": ev.get("startTime"), "en_vivo": bool(ev.get("isLive")),
                      "mercados": len(ms), "mercados_jugador": len(jug), "mercados_soportados": len(sop),
                      "props_motor": props_motor.get(ev.get("name"), 0), "registradas": reg.get(ev.get("name"), 0),
                      "casas_referencia": casas.get((h, a), casas.get((a, h), 0)) if casas else None})
    alertas = []
    for f in filas:
        otros = [g["mercados_soportados"] for g in filas if g is not f and g["mercados_soportados"] > 0]
        med = statistics.median(otros) if otros else None
        if f["mercados_soportados"] == 0:
            alertas.append((f, "sin_mercados_jugador_soportados",
                            f"{f['mercados_jugador']} mercados de jugador en Betano, ninguno de los que usa el motor"))
        elif med and f["mercados_soportados"] < 0.25 * med:
            alertas.append((f, "mercados_jugador_bajos", f"{f['mercados_soportados']} soportados vs mediana {med:g}"))
        if f["props_motor"] > 0 and f["registradas"] == 0 and not f["en_vivo"]:
            alertas.append((f, "sin_registro", f"motor {f['props_motor']} props, registradas 0"))
        if f["casas_referencia"] == 0 and f["mercados_soportados"] > 0:
            alertas.append((f, "sin_referencia", "The Odds API sin casas para este partido"))
    return filas, alertas


def guardar(filas, alertas, t, escribir=True):
    for f, tipo, det in alertas:
        print(f"::warning::Cobertura {f['partido']}: {tipo} ({det})")
    if not escribir:
        return
    carpeta = os.path.join(DIR, t.strftime("%Y-%m-%d"))
    os.makedirs(carpeta, exist_ok=True)
    with open(os.path.join(carpeta, t.strftime("%H%M") + ".json"), "w", encoding="utf-8") as fh:
        json.dump({"generado": t.isoformat(timespec="seconds"), "partidos": filas,
                   "alertas": [{"partido": f["partido"], "tipo": tipo, "detalle": d} for f, tipo, d in alertas]},
                  fh, ensure_ascii=False, indent=1)
    if alertas:
        nuevo = not os.path.exists(ALERTAS)
        with open(ALERTAS, "a", newline="", encoding="utf-8") as fh:
            w = csv.DictWriter(fh, fieldnames=ALERTA_COLS)
            if nuevo:
                w.writeheader()
            for f, tipo, det in alertas:
                w.writerow({"fecha": t.date().isoformat(), "hora": t.strftime("%H:%M:%S"), "partido": f["partido"],
                            "inicio": f["inicio"], "tipo": tipo, "detalle": det})


def _json(ruta):
    try:
        return json.load(open(ruta, encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return {}


def main():
    ruta = sys.argv[1] if len(sys.argv) > 1 else os.path.join(ROOT, "data", "ultimo_nba.json")
    betano = _json(ruta)
    fecha = _fecha_local(betano.get("generado")) or datetime.now(SCL).date().isoformat()
    motor = _json(os.path.join(ROOT, "data", "motor", "ultimo.json"))
    ref = _json(os.path.join(ROOT, "data", "referencia", "ultimo_nba_props.json"))
    rp = os.path.join(ROOT, "data", "registro", "props.csv")
    registro = list(csv.DictReader(open(rp, encoding="utf-8"))) if os.path.exists(rp) else []
    filas, alertas = calcular(betano, motor, registro, ref, fecha)
    for f in filas:
        print(f"{f['partido']}: mercados {f['mercados']} · de jugador {f['mercados_jugador']} · soportados "
              f"{f['mercados_soportados']} · motor {f['props_motor']} · registradas {f['registradas']} · casas {f['casas_referencia']}")
    guardar(filas, alertas, datetime.now(timezone.utc).astimezone(SCL), escribir=False)


if __name__ == "__main__":
    main()
