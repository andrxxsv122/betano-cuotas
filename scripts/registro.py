"""Registro del Prop Lab: guarda las props ANTES del partido y las liquida después.

  python scripts/registro.py registrar   -> agrega a data/registro/props.csv las props del motor
                                            (con precio justo o línea más/menos de Betano) de
                                            partidos que aún no empiezan. Una fila por prop
                                            (la primera vez que se vio: precio pre-partido).
  python scripts/registro.py liquidar    -> completa resultado con data/estadisticas (ESPN) y
                                            escribe data/registro/resumen.json

Stake plano de 1 unidad por fila. Es un registro de prueba (sin plata), para medir el motor.
"""
import csv
import json
import os
import re
import sys
import unicodedata
from collections import defaultdict
from datetime import datetime, timedelta, timezone

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DIR = os.path.join(ROOT, "data", "registro")
CSV = os.path.join(DIR, "props.csv")
MOTOR = os.path.join(ROOT, "data", "motor", "ultimo.json")
STATS = os.path.join(ROOT, "data", "estadisticas", "jugadores_partidos.csv")
CHILE = timezone(timedelta(hours=-3))
ET = timezone(timedelta(hours=-5))
COLS = ["registrado", "fecha_et", "partido", "inicio", "jugador", "equipo", "stat", "linea", "lado", "tipo",
        "cuota", "prob_justa", "puntos", "ev", "casas", "casas_dos", "prob_modelo", "puntos_modelo", "L10", "temporada", "min5", "alarmas", "clase",
        "linea_mercado_dif", "resultado", "valor_real", "ganancia",
        # desde el 11/12/2026 (auditoría): extremo bajo, versión del método y de las reglas, y cuota de cierre (CLV)
        "prob_baja", "puntos_bajo", "metodo", "reglas", "cuota_cierre", "prob_cierre", "clv",
        # desde el 19/12/2026: estado de liquidación explícito (las filas antiguas quedan vacías; su estado se deriva en estados.py)
        "estado", "motivo_estado", "liquidado_en", "version_liquidacion",
        # desde el 21/12/2026 (cierre v2): hora real de captura y minutos antes del inicio. Vacías en filas antiguas;
        # un cierre con cierre_metodo vacío es del método anterior (ventana de 150 min, sin hora registrada).
        "cierre_capturado", "cierre_min_antes", "cierre_ref_min_antes", "cierre_calidad", "cierre_metodo"]
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import estados as EST  # noqa: E402  (estados de liquidación y vista derivada, desde el 19/12/2026)
import reglas as RG  # noqa: E402  (fuente única de reglas: motor, registro, panel y juez)

# Reglas congeladas (ver REGLAS_PROP_LAB.md). Solo se evalúan "fuera de muestra" las filas con esta versión.
REGLAS = RG.VERSION_REGLAS
INICIO_V2 = "2026-12-11"


def norm(nombre):
    s = unicodedata.normalize("NFKD", nombre or "").encode("ascii", "ignore").decode().lower()
    s = re.sub(r"[.'`-]", " ", s)
    s = re.sub(r"\b(jr|sr|ii|iii|iv|v)\b", " ", s)
    return " ".join(s.split())


def leer():
    if not os.path.exists(CSV):
        return []
    with open(CSV, encoding="utf-8") as f:
        return list(csv.DictReader(f))


def escribir(filas):
    os.makedirs(DIR, exist_ok=True)
    with open(CSV, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=COLS)
        w.writeheader()
        w.writerows(filas)


def frac(t):
    if not t:
        return None
    a, b = t.split("/")
    return int(a) / int(b) if int(b) else None


def alarmas(p, st):
    """Delegado en scripts/reglas.py (misma lógica v2)."""
    return RG.alarmas(p, st)


def clase(p, al):
    return RG.clase(p, al)


def registrar():
    filas = leer()
    vistos = {(r["fecha_et"], norm(r["jugador"]), r["stat"], r["linea"], r["lado"]) for r in filas}
    m = json.load(open(MOTOR, encoding="utf-8"))
    ahora = datetime.now(timezone.utc)
    nuevas = 0
    distintas = 0
    for p in m["props"]:
        st = p.get("stats")
        if not st or (p.get("prob_justa") is None and p["tipo"] != "mas/menos" and p.get("prob_modelo") is None):
            continue
        ini = datetime.fromisoformat(p["inicio"].replace("Z", "+00:00"))
        if ini <= ahora:
            continue
        fecha_et = ini.astimezone(ET).date().isoformat()
        k = (fecha_et, norm(p["jugador"]), p["stat"], str(p["linea"]), p["lado"])
        if k in vistos:
            continue
        al = alarmas(p, st)
        cl = clase(p, al)
        if p.get("clase") is not None and p["clase"] != cl:
            distintas += 1
            print(f"AVISO clase distinta motor/registro: {p['jugador']} {p['stat']} {p['linea']} {p['lado']}: {p['clase']} vs {cl}", file=sys.stderr)
        filas.append({
            "registrado": datetime.now(CHILE).isoformat(timespec="minutes"), "fecha_et": fecha_et,
            "partido": p["partido"], "inicio": p["inicio"], "jugador": p["jugador"], "equipo": st["equipo"],
            "stat": p["stat"], "linea": p["linea"], "lado": p["lado"], "tipo": p["tipo"], "cuota": p["cuota"],
            "prob_justa": p.get("prob_justa") if p.get("prob_justa") is not None else "",
            "puntos": p.get("puntos") if p.get("puntos") is not None else "",
            "ev": p.get("ventaja") if p.get("ventaja") is not None else "",
            "casas": len(p["casas_ref"]), "casas_dos": p.get("casas_dos", ""),
            "prob_modelo": p.get("prob_modelo") if p.get("prob_modelo") is not None else "",
            "puntos_modelo": p.get("puntos_modelo") if p.get("puntos_modelo") is not None else "", "L10": st.get("L10"), "temporada": st.get("temporada"),
            "min5": st.get("min5"), "alarmas": "; ".join(al), "clase": cl,
            "linea_mercado_dif": ((abs(p["linea_mercado"]["dif"]) if p["linea_mercado"]["a_favor"] else -abs(p["linea_mercado"]["dif"])) if p.get("linea_mercado") else ""),
            "resultado": "", "valor_real": "", "ganancia": "",
            "prob_baja": p.get("prob_baja") if p.get("prob_baja") is not None else "",
            "puntos_bajo": p.get("puntos_bajo") if p.get("puntos_bajo") is not None else "",
            "metodo": (m.get("referencia") or {}).get("metodo") or "proporcional", "reglas": REGLAS,
            "cuota_cierre": "", "prob_cierre": "", "clv": "",
        })
        vistos.add(k)
        nuevas += 1
    escribir(filas)
    print(f"Registradas {nuevas} props nuevas (total {len(filas)}); clases distintas motor/registro: {distintas}")
    if distintas:
        sys.exit(2)


def valor(f, stat):
    g = lambda k: float(f[k]) if f.get(k) not in (None, "") else None  # noqa: E731
    p, r, a = g("pts"), g("reb"), g("ast")
    if stat in ("pts", "reb", "ast", "triples", "pra", "rob", "tap"):
        return g(stat)
    if None in (p, r, a):
        return None
    return {"ra": r + a, "pr": p + r, "pa": p + a}[stat]


def liquidar():
    """Liquida solo con finales confirmados en ESPN (desde el 19/12/2026, estados explícitos):
    fila faltante -> por_verificar (NO se anula); no jugó -> anulada/no_jugo; línea entera igualada -> empate;
    estadística ausente -> fallo_datos. Las filas ya liquidadas nunca se tocan."""
    filas = leer()
    idx = EST.IndiceESPN(STATS)
    ahora = datetime.now(CHILE).isoformat(timespec="minutes")
    hechas, cuenta = 0, {}
    for r in filas:
        if r["resultado"]:
            continue
        d = EST.decidir(r, idx)
        cuenta[d["estado"]] = cuenta.get(d["estado"], 0) + 1
        r["estado"], r["motivo_estado"] = d["estado"], d["motivo_estado"]
        if d["resultado"]:
            r["resultado"] = d["resultado"]
            r["ganancia"] = d.get("ganancia", "")
            r["valor_real"] = d.get("valor_real", "")
            r["liquidado_en"], r["version_liquidacion"] = ahora, EST.VERSION_LIQ
            hechas += 1
    escribir(filas)
    resumen(filas)
    print(f"Liquidadas {hechas}; estados de las filas sin resultado previo: {cuenta}")


def clv_resumen(filas):
    """CLV = (prob. justa de cierre - prob. implícita de la cuota registrada) en puntos. Positivo = le ganamos al cierre."""
    out = {}
    con = [r for r in filas if r.get("clv") not in (None, "")]
    for nombre, xs in [("todas", con), ("valor", [r for r in con if r["clase"] == "valor"]),
                       ("buena", [r for r in con if r["clase"] == "buena"]), ("limpia", [r for r in con if r["clase"] == "limpia"])]:
        if xs:
            v = [float(r["clv"]) for r in xs]
            out[nombre] = {"n": len(xs), "clv_medio": round(sum(v) / len(v), 2),
                           "pct_positivo": round(100 * sum(1 for x in v if x > 0) / len(v), 1)}
        else:
            out[nombre] = {"n": 0}
    return out


METODO_CIERRE = "cierre-v2-2026-12-21"
OBJ_MIN, OBJ_MAX, ACEPTA_MIN = 15, 30, 5  # minutos antes del inicio: objetivo 15–30; aceptable 5–30
LOG = os.path.join(DIR, "cierres_log.csv")
LOG_COLS = ["corrida", "simulado", "partido", "inicio", "inicio_efectivo", "betano_capturado", "min_antes_betano",
            "ref_descargado", "min_antes_ref", "calidad", "motivo", "filas_escritas", "filas_con_clv", "filas_sin_cuota",
            "metodo"]


def _dt(x):
    if not x:
        return None
    try:
        d = datetime.fromisoformat(str(x).replace("Z", "+00:00"))
    except ValueError:
        return None
    return d if d.tzinfo else d.replace(tzinfo=CHILE)


def evaluar_captura(ini, betano_cap, ref_desc, en_vivo=False, obj_generado=None):
    """Decide si una captura vale como cierre. Devuelve (acepta, calidad, motivo, min_b, min_r, usar_ref).
    Nunca acepta una cuota tomada en el inicio o después; tampoco una de más de OBJ_MAX minutos antes."""
    if betano_cap is None:
        return False, "", "sin_hora_de_captura_betano", None, None, False
    if obj_generado is not None and betano_cap < obj_generado - timedelta(minutes=1):
        return False, "", "captura_betano_anterior_a_esta_corrida", None, None, False
    min_b = round((ini - betano_cap).total_seconds() / 60, 1)
    min_r = round((ini - ref_desc).total_seconds() / 60, 1) if ref_desc else None
    if en_vivo or min_b <= 0:
        return False, "", "posterior_al_inicio", min_b, min_r, False
    if min_b < ACEPTA_MIN:
        return False, "", "demasiado_cerca_del_inicio", min_b, min_r, False
    if min_b > OBJ_MAX:
        return False, "", "demasiado_temprano", min_b, min_r, False
    calidad = "objetivo" if min_b >= OBJ_MIN else "tardia"
    usar_ref = (ref_desc is not None and min_r is not None and min_r > 0
                and (obj_generado is None or ref_desc >= obj_generado - timedelta(minutes=1)))
    motivo = "ok" if usar_ref else ("ref_ausente_o_antigua" if ref_desc is None or (obj_generado and ref_desc < obj_generado - timedelta(minutes=1))
                                   else "ref_posterior_al_inicio")
    return True, calidad, motivo, min_b, min_r, usar_ref


def _evento_betano(partido, eventos):
    pt = partido.lower()
    for ev in eventos:
        h, a = (ev.get("homeTeam") or "").lower(), (ev.get("awayTeam") or "").lower()
        if h and a and h in pt and a in pt:
            return ev
    return None


def cierre_v2(ruta_obj):
    """Cierre v2 (desde el 21/12/2026): solo los partidos de la compuerta; minutos exactos antes del inicio;
    nunca una cuota posterior al inicio; nunca sobrescribe un cierre ya guardado; deja traza en cierres_log.csv."""
    obj = json.load(open(ruta_obj, encoding="utf-8"))
    simulado = bool(obj.get("simulado"))
    obj_gen = _dt(obj.get("generado"))
    m = json.load(open(MOTOR, encoding="utf-8"))
    betano_cap = _dt(m.get("betano_generado"))
    ref_desc = _dt((m.get("referencia") or {}).get("descargado"))
    bet_path = os.path.join(ROOT, "data", "ultimo_nba.json")
    eventos = json.load(open(bet_path, encoding="utf-8")).get("partidos", []) if os.path.exists(bet_path) else []
    idx = {}
    for p in m.get("props", []):
        idx[(norm(p["jugador"]), p["stat"], float(p["linea"]), p["lado"], p.get("partido"))] = p
    filas = leer()
    corrida = datetime.now(CHILE).isoformat(timespec="seconds")
    log, errores_tecnicos, total = [], 0, 0
    for o in obj.get("partidos", []):
        ini_reg = _dt(o["inicio"])
        ev = _evento_betano(o["partido"], eventos)
        ini_bet = _dt(ev.get("startTime")) if ev else None
        ini = min(x for x in (ini_reg, ini_bet) if x)  # el inicio más temprano conocido (conservador)
        acepta, calidad, motivo, min_b, min_r, usar_ref = evaluar_captura(
            ini, betano_cap, ref_desc, en_vivo=bool(ev and ev.get("isLive")), obj_generado=obj_gen)
        if motivo in ("sin_hora_de_captura_betano", "captura_betano_anterior_a_esta_corrida"):
            errores_tecnicos += 1
        escritas = con_clv = sin_cuota = 0
        if acepta:
            for r in filas:
                if r["partido"] != o["partido"] or r["inicio"] != o["inicio"] or r["resultado"] or r.get("cuota_cierre"):
                    continue
                p = idx.get((norm(r["jugador"]), r["stat"], float(r["linea"]), r["lado"], r["partido"]))
                if not p:
                    sin_cuota += 1
                    continue
                r["cuota_cierre"] = p["cuota"]
                if usar_ref and p.get("prob_justa") is not None:
                    r["prob_cierre"] = p["prob_justa"]
                    r["clv"] = round((p["prob_justa"] - 1 / float(r["cuota"])) * 100, 1)
                    r["cierre_ref_min_antes"] = min_r
                    con_clv += 1
                r["cierre_capturado"] = betano_cap.isoformat(timespec="seconds")
                r["cierre_min_antes"] = min_b
                r["cierre_calidad"] = calidad
                r["cierre_metodo"] = METODO_CIERRE
                escritas += 1
            if escritas == 0:
                motivo = "sin_props_coincidentes"
        total += escritas
        log.append({"corrida": corrida, "simulado": "1" if simulado else "", "partido": o["partido"], "inicio": o["inicio"],
                    "inicio_efectivo": ini.isoformat(), "betano_capturado": betano_cap.isoformat() if betano_cap else "",
                    "min_antes_betano": "" if min_b is None else min_b, "ref_descargado": ref_desc.isoformat() if ref_desc else "",
                    "min_antes_ref": "" if min_r is None else min_r, "calidad": calidad, "motivo": motivo,
                    "filas_escritas": escritas, "filas_con_clv": con_clv, "filas_sin_cuota": sin_cuota, "metodo": METODO_CIERRE})
        print(f"{o['partido']} · {calidad or 'rechazada'} · {motivo} · Betano {min_b} min antes · referencia {min_r} min antes · "
              f"filas {escritas} (con CLV {con_clv}, sin cuota {sin_cuota})")
        if motivo not in ("ok",):
            print(f"::warning::Cierre {o['partido']}: {motivo}")
    if simulado:
        print("SIMULACIÓN: no se escribe el registro ni el log.")
    else:
        escribir(filas)
        resumen(filas)
        nuevo = not os.path.exists(LOG)
        with open(LOG, "a", newline="", encoding="utf-8") as f:
            w = csv.DictWriter(f, fieldnames=LOG_COLS)
            if nuevo:
                w.writeheader()
            w.writerows(log)
    print(f"Cierre v2: {total} props actualizadas en {len(log)} partidos")
    if errores_tecnicos and errores_tecnicos == len(log):
        print("::error::La captura de Betano no es de esta corrida o no tiene hora: no se registró nada.")
        sys.exit(1)


def cierre():
    """Con una corrida del motor cerca del inicio, guarda la cuota de Betano y el precio justo de cierre
    de las props de hoy que aún no empiezan (la última corrida antes del inicio es la que queda)."""
    ruta_obj = os.environ.get("CIERRE_OBJETIVO")
    if ruta_obj and os.path.exists(ruta_obj):
        return cierre_v2(ruta_obj)
    filas = leer()
    m = json.load(open(MOTOR, encoding="utf-8"))
    ahora = datetime.now(timezone.utc)
    ventana = timedelta(minutes=int(os.environ.get("VENTANA_MIN") or 150))
    idx = {(norm(p["jugador"]), p["stat"], float(p["linea"]), p["lado"]): p for p in m["props"]}
    hechas = 0
    for r in filas:
        if r["resultado"] or not r.get("inicio"):
            continue
        ini = datetime.fromisoformat(r["inicio"].replace("Z", "+00:00"))
        if ini <= ahora or ini > ahora + ventana:  # solo partidos por empezar dentro de la ventana del cierre
            continue
        p = idx.get((norm(r["jugador"]), r["stat"], float(r["linea"]), r["lado"]))
        if not p:
            continue
        r["cuota_cierre"] = p["cuota"]
        if p.get("prob_justa") is not None:
            r["prob_cierre"] = p["prob_justa"]
            r["clv"] = round((p["prob_justa"] - 1 / float(r["cuota"])) * 100, 1)
        r["cierre_metodo"] = "cierre-v1-ventana" + str(int(ventana.total_seconds() // 60))
        hechas += 1
    escribir(filas)
    resumen(filas)
    print(f"Cierre: {hechas} props actualizadas")


def resumen(filas):
    liq = [r for r in filas if r["resultado"] in ("ganada", "perdida")]

    def una_por_jugador(xs, minimo):
        """Una fila por (día, jugador, estadística): la de mayor ventaja, para que las escaleras no cuenten varias veces."""
        mejor = {}
        for r in xs:
            if r["puntos"] == "" or int(r["casas"] or 0) < 3:
                continue
            k = (r["fecha_et"], r["jugador"], r["stat"])
            if k not in mejor or float(r["puntos"]) > float(mejor[k]["puntos"]):
                mejor[k] = r
        return [r for r in mejor.values() if float(r["puntos"]) >= minimo]

    def grupo(xs):
        n = len(xs)
        if not n:
            return {"n": 0}
        g = sum(1 for r in xs if r["resultado"] == "ganada")
        u = sum(float(r["ganancia"]) for r in xs)
        pj = [float(r["prob_justa"]) for r in xs if r["prob_justa"] != ""]
        imp = [1 / float(r["cuota"]) for r in xs]
        return {"n": n, "ganadas": g, "pct": round(100 * g / n, 1), "unidades": round(u, 2),
                "roi": round(100 * u / n, 1), "prob_justa_media": round(100 * sum(pj) / len(pj), 1) if pj else None,
                "implicita_media": round(100 * sum(imp) / n, 1)}

    con_ref = [r for r in liq if r["puntos"] != ""]
    tramos = [("≤ -6", -99, -6), ("-6 a -3", -6, -3), ("-3 a 0", -3, 0), ("0 a 3", 0, 3), ("3 a 6", 3, 6), ("≥ 6", 6, 99)]
    calib = []
    for a in range(30, 95, 10):
        xs = [r for r in con_ref if a <= 100 * float(r["prob_justa"]) < a + 10]
        if xs:
            calib.append({"tramo": f"{a}-{a+10}%", **grupo(xs)})
    por_dia = defaultdict(list)
    for r in liq:
        por_dia[r["fecha_et"]].append(r)
    salida = {
        "generado": datetime.now(CHILE).isoformat(timespec="minutes"),
        "registradas": len(filas), "pendientes": sum(1 for r in filas if not r["resultado"]),
        "anuladas": sum(1 for r in filas if r["resultado"] == "anulada"),
        "todas": grupo(liq),
        "con_referencia": grupo(con_ref),
        "ventaja_positiva_3casas": grupo([r for r in con_ref if float(r["puntos"]) > 0 and int(r["casas"]) >= 3]),
        "valor": grupo([r for r in liq if r["clase"] == "valor"]),
        "buena": grupo([r for r in liq if r["clase"] == "buena"]),
        # "limpia": 0-2 pts, 3+ casas, sin alarmas. Incluye las filas anteriores al 11/12 que cumplían la condición (clase "leve" sin alarmas).
        "limpia": grupo([r for r in con_ref if r["clase"] in ("limpia", "leve") and float(r["puntos"]) > 0 and int(r["casas"]) >= 3 and not r["alarmas"]]),
        "limpia_desde_0712": grupo([r for r in con_ref if r["fecha_et"] >= "2026-12-07" and r["clase"] in ("limpia", "leve") and float(r["puntos"]) > 0 and int(r["casas"]) >= 3 and not r["alarmas"]]),
        "modelo_propio_4pts": grupo([r for r in liq if r.get("puntos_modelo") not in (None, "") and float(r["puntos_modelo"]) >= 4]),
        "modelo_propio_4pts_sin_ref": grupo([r for r in liq if r.get("puntos_modelo") not in (None, "") and float(r["puntos_modelo"]) >= 4 and r["puntos"] == ""]),
        "robos_tapones_menos": grupo([r for r in liq if r["stat"] in ("rob", "tap") and r["lado"] == "menos"]),
        "robos_tapones_mas": grupo([r for r in liq if r["stat"] in ("rob", "tap") and r["lado"] == "mas"]),
        "linea_distinta_a_favor": grupo([r for r in liq if r.get("linea_mercado_dif") not in (None, "") and float(r["linea_mercado_dif"]) != 0 and not str(r["linea_mercado_dif"]).startswith("-")]),
        "linea_distinta_a_favor_1pt": grupo([r for r in liq if r.get("linea_mercado_dif") not in (None, "") and not str(r["linea_mercado_dif"]).startswith("-") and abs(float(r["linea_mercado_dif"])) >= 1]),
        "uno_por_jugador_ventaja": grupo(una_por_jugador(liq, 0.0001)),
        "uno_por_jugador_2pts": grupo(una_por_jugador(liq, 2)),
        "sin_alarmas_ventaja_positiva": grupo([r for r in con_ref if float(r["puntos"]) > 0 and not r["alarmas"]]),
        "racha_L10_70_mas": grupo([r for r in liq if r["L10"] and frac(r["L10"]) is not None and frac(r["L10"]) >= 0.7]),
        # --- Fuera de muestra: solo filas con las reglas congeladas v2 (desde el 11/12/2026) ---
        "v2_fuera_de_muestra": {
            "desde": INICIO_V2,
            "todas": grupo([r for r in liq if r.get("reglas") == REGLAS]),
            "valor": grupo([r for r in liq if r.get("reglas") == REGLAS and r["clase"] == "valor"]),
            "buena": grupo([r for r in liq if r.get("reglas") == REGLAS and r["clase"] == "buena"]),
            "limpia": grupo([r for r in liq if r.get("reglas") == REGLAS and r["clase"] == "limpia"]),
            "uno_por_jugador_ventaja": grupo(una_por_jugador([r for r in liq if r.get("reglas") == REGLAS], 0.0001)),
            # props correlacionadas: una sola "Buena"/"Limpia" por partido (la de más puntos), para no contar dos veces el mismo guion
            "buena_limpia_una_por_partido": grupo(list({(r["fecha_et"], r["partido"]): r for r in sorted(
                [r for r in liq if r.get("reglas") == REGLAS and r["clase"] in ("buena", "limpia")], key=lambda r: float(r["puntos"]))}.values())),
            "ventaja_extremo_bajo_positiva": grupo([r for r in liq if r.get("reglas") == REGLAS and r.get("puntos_bajo") not in (None, "") and float(r["puntos_bajo"]) > 0]),
        },
        # --- CLV: ventaja contra el precio justo cerca del inicio (prob_cierre) ---
        "clv": clv_resumen(filas),
        # desde el 21/12/2026: cierre v2 (15–30 min, hora real) separado del histórico (ventana 150 min)
        "clv_v2": clv_resumen([r for r in filas if r.get("cierre_metodo") == METODO_CIERRE]),
        "clv_v1": clv_resumen([r for r in filas if r.get("clv") not in (None, "") and r.get("cierre_metodo") != METODO_CIERRE]),
        "por_puntos": [{"tramo": n, **grupo([r for r in con_ref if a <= float(r["puntos"]) < b])} for n, a, b in tramos],
        "calibracion": calib,
        "por_stat": {s: grupo([r for r in liq if r["stat"] == s]) for s in sorted({r["stat"] for r in liq})},
        "por_lado": {s: grupo([r for r in liq if r["lado"] == s]) for s in ("mas", "menos")},
        "por_dia": [{"fecha": d, **grupo(xs), **{"ventaja_pos": grupo([r for r in xs if r["puntos"] != "" and float(r["puntos"]) > 0 and int(r["casas"]) >= 3])}}
                    for d, xs in sorted(por_dia.items())],
    }
    # Desde el 19/12/2026: estados derivados (pendiente / por_verificar / no_jugo / empate / fallo_datos / liquidada)
    # y reporte determinista con denominadores, referencia observada vs estimada, pesos simulados y sensibilidad.
    import reporte_diario as REP  # noqa: E402
    rep = REP.construir(filas)
    REP.escribir(rep)
    salida["estados"] = rep["registro"]["estados"]
    salida["reporte"] = rep
    with open(os.path.join(DIR, "resumen.json"), "w", encoding="utf-8") as f:
        json.dump(salida, f, ensure_ascii=False, indent=1)


if __name__ == "__main__":
    {"registrar": registrar, "liquidar": liquidar, "cierre": cierre}[sys.argv[1] if len(sys.argv) > 1 else "registrar"]()
