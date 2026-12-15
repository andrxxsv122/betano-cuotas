"""Prepara los debates de bots del día para que los vean también quienes no tienen Claude.

Elige hasta MAX props de partidos que no han empezado: primero "Valor" y "Buena"
(3+ casas, al menos 2 con los dos lados, sin alarmas); si faltan, las "Leve" con mejor ventaja
y la misma calidad de precio. Para cada una escribe en data/debates/AAAA-MM-DD/:
  prompt_N.txt   instrucción completa para UN agente que hace de los 10 bots y el juez
  lista.json     [{"n", "clave", "jugador", ...}]
La tarea diaria lanza un agente por prompt, junta las respuestas (JSON) en veredictos.json
y lo publica en el panel. La clave es la misma que usa el panel: partido|jugador|stat|linea|lado.
"""
import json
import os
import sys
from datetime import datetime, timedelta, timezone

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CHILE = timezone(timedelta(hours=-3))
MAX = int(sys.argv[1]) if len(sys.argv) > 1 else 4
NOM = {"pts": "Puntos", "reb": "Rebotes", "ast": "Asistencias", "pra": "P+R+A", "ra": "Reb+Ast",
       "pr": "Pts+Reb", "pa": "Pts+Ast", "triples": "Triples", "rob": "Robos", "tap": "Tapones"}

BOTS = [
    ("pre", "Precio", "Eres un apostador profesional de precios. Solo crees en el precio: si la cuota paga más que la probabilidad justa del mercado, apuestas; si no, no. Las rachas te dan igual.", "precio"),
    ("rac", "Rachas", "Crees en la forma reciente. Si el jugador viene cumpliendo esta línea seguido, apuestas a que sigue.", "rachas"),
    ("reg", "Regresión", "Crees en la regresión a la media: las rachas extremas se corrigen. Comparas lo reciente con la temporada y apuestas a que todo vuelve al promedio.", "regresion"),
    ("min", "Minutos y rol", "Para ti todo depende de la oportunidad: minutos, rol, lesiones y bajas de compañeros. Sin minutos no hay estadística.", "minutos"),
    ("riv", "Rival", "Analizas el cruce: cómo le fue contra el rival de hoy y contra los rivales recientes. Desconfías de los promedios que no miran al rival.", "rival"),
    ("var", "Varianza", "Mides el riesgo: qué tan disperso es el jugador, qué tan lejos está la línea del piso y del promedio, y cuántas veces quedó cerca de la línea.", "varianza"),
    ("cal", "Calidad de datos", "Juzgas si los datos alcanzan para decidir: tamaño de muestra, casas de referencia (y cuántas tienen los dos lados), tipo de línea y alarmas. Si la base es débil, dices PASAR.", "calidad"),
    ("dia", "Abogado del diablo", "Tu trabajo es encontrar por qué esta apuesta va a PERDER. Aunque te guste, buscas la falla.", "todo"),
    ("mod", "Modelo propio", "Solo crees en tu modelo independiente: tasa por minuto del jugador por los minutos esperados (Poisson), sin mirar a las casas. Comparas su probabilidad con la implícita de Betano. Siempre eliges lado: A FAVOR si tu modelo da más que la implícita y EN CONTRA si da menos; PASAR solo si el modelo no tiene número.", "modelo"),
    ("agr", "Agresivo", "Buscas valor y aceptas riesgo: si el valor esperado es positivo, vale la pena aunque la racha no acompañe.", "todo"),
]
# Reglas v2 (REGLAS_PROP_LAB.md). Desde el 15/12/2026 el texto del juez dice lo mismo que el motor:
# "Buena"/"Limpia" se definen con el PROMEDIO; el extremo bajo es un dato más, no un filtro. Stake con la
# fórmula de gestion_de_banca (1 u = 2 % de la banca). Esto cambia solo a los bots, no las clases del registro.
REGLAS = ('Reglas del usuario (v2, iguales a las del motor): "Valor" = 6+ puntos de ventaja con el promedio Y 6+ con el extremo bajo '
          '(puntos_ventaja_extremo_bajo, la casa más pesimista), 3+ casas (2+ con los dos lados), sin alarmas, hasta 1 u. '
          '"Buena" (en prueba) = 2 a 6 puntos con el PROMEDIO (puntos_ventaja), 3+ casas (2+ con los dos lados), sin alarmas, solo simple, hasta 0,5 u. '
          '"Limpia" (en prueba) = más de 0 y menos de 2 puntos con el PROMEDIO, mismas condiciones, solo simple, hasta 0,25 u. '
          'El extremo bajo NO define Buena ni Limpia: si es negativo es un dato en contra que pesas, no una exclusión automática. '
          'Usa los puntos que vienen en los datos; no los recalcules. Con cualquier alarma, máximo "Precio justo" y fuera de combinadas. '
          'Muestra los datos en contra; no presentes posibilidades como certezas. '
          'Stake: p = extremo bajo de TU rango de probabilidad; Kelly = (p × cuota − 1) / (cuota − 1); stake en u = (Kelly / 4) / 0,02 '
          '(1 u = 2 % de la banca), redondeado a 0,05 u, 0 si es negativo, con el tope de la categoría.')


def frac(t):
    return [int(x) for x in t.split("/")] if t else None


def alarmas(p, st):
    a = []
    l10 = frac(st.get("L10"))
    if l10 and l10[1] and l10[0] / l10[1] < 0.5:
        a.append("Racha L10 en contra")
    if 0 < len(p["casas_ref"]) < 3:
        a.append("Pocas casas")
    if st.get("min5") is not None and st["min5"] < 18:
        a.append("Pocos minutos")
    if p.get("prob_justa") is not None and p.get("casas_dos", 0) < 2:
        a.append("Precio estimado")
    if p.get("lesion"):
        a.append("Lesión: " + p["lesion"])
    if p.get("bajas_nuevas"):
        a.append("Posible cambio de rol")
    if (p.get("historial_betano") or {}).get("caro") and (p.get("prob_justa") is None or (p.get("puntos") or 0) <= 0):
        a.append("Mercado caro en Betano (historial)")
    return a


def datos(p, st, area):
    base = {"jugador": p["jugador"], "equipo": st["equipo"], "partido": p["partido"],
            "apuesta": f'{"Más" if p["lado"] == "mas" else "Menos"} de {p["linea"]} {NOM[p["stat"]]}',
            "cuota_betano": p["cuota"], "prob_implicita_betano": round(100 / p["cuota"], 1)}
    ac = {"L5": frac(st["L5"]), "L10": frac(st["L10"]), "L15": frac(st["L15"]), "temporada": frac(st["temporada"])}
    dias = (datetime.now(CHILE).date() - datetime.fromisoformat(st["ultimo_partido"]).date()).days
    if area == "precio":
        return {**base, "prob_justa_referencia": round(100 * p["prob_justa"], 1), "casas_referencia": p["casas_ref"],
                "casas_con_los_dos_lados": p.get("casas_dos", 0), "puntos_ventaja": p.get("puntos"), "puntos_ventaja_extremo_bajo": p.get("puntos_bajo"),
                "historial_betano_en_este_mercado": p.get("historial_betano")}
    if area == "rachas":
        return {**base, "aciertos_de_este_lado": ac, "ultimos10_del_mas_reciente": st["ult10"]}
    if area == "regresion":
        return {**base, "linea": p["linea"], "promedio_ultimos10": st["prom10"], "ultimos10_del_mas_reciente": st["ult10"],
                "aciertos_temporada": ac["temporada"], "aciertos_L5": ac["L5"]}
    if area == "minutos":
        return {**base, "minutos_promedio_L5": st["min5"], "dias_desde_ultimo_partido": dias, "piso_ultimos10": st["piso10"],
                "ultimos10_del_mas_reciente": st["ult10"], "estado_en_reporte_de_lesiones": p.get("lesion") or "no figura",
                "bajas_nuevas_de_titulares_en_su_equipo": p.get("bajas_nuevas") or []}
    if area == "rival":
        return {**base, "rival_hoy": st.get("rival_hoy"), "valores_contra_rival_hoy": st.get("vs_rival"),
                "ultimos10": [f"{v} vs {r}" for v, r in zip(st["ult10"], st["rivales10"])]}
    if area == "varianza":
        return {**base, "linea": p["linea"], "ultimos10_del_mas_reciente": st["ult10"], "piso_ultimos10": st["piso10"],
                "promedio_ultimos10": st["prom10"]}
    if area == "modelo":
        pm = p.get("prob_modelo")
        return {**base, "linea": p["linea"], "prob_modelo_propio": round(100 * pm, 1) if pm is not None else "sin modelo",
                "puntos_modelo_vs_betano": p.get("puntos_modelo"), "minutos_promedio_L5": st["min5"],
                "promedio_ultimos10": st["prom10"], "aciertos_temporada": ac["temporada"],
                "nota": "modelo propio en prueba, sin validar: no usa precios de otras casas"}
    if area == "calidad":
        return {**base, "partidos_en_temporada": ac["temporada"][1] if ac["temporada"] else 0,
                "casas_referencia": len(p["casas_ref"]), "casas_con_los_dos_lados": p.get("casas_dos", 0),
                "tipo_linea": p["tipo"], "alarmas": alarmas(p, st), "dias_desde_ultimo_partido": dias}
    return {**base, "prob_justa_referencia": round(100 * p["prob_justa"], 1), "casas_referencia": p["casas_ref"],
            "casas_con_los_dos_lados": p.get("casas_dos", 0), "puntos_ventaja": p.get("puntos"), "puntos_ventaja_extremo_bajo": p.get("puntos_bajo"),
            "aciertos_de_este_lado": ac, "ultimos10_del_mas_reciente": st["ult10"], "rivales10": st["rivales10"],
            "rival_hoy": st.get("rival_hoy"), "valores_contra_rival_hoy": st.get("vs_rival"), "piso10": st["piso10"],
            "promedio10": st["prom10"], "minutos_L5": st["min5"], "dias_desde_ultimo_partido": dias,
            "estado_en_reporte_de_lesiones": p.get("lesion") or "no figura",
            "bajas_nuevas_de_titulares_en_su_equipo": p.get("bajas_nuevas") or [], "alarmas": alarmas(p, st),
            "historial_betano_en_este_mercado": p.get("historial_betano")}


def prompt(p, st):
    partes = [
        "No uses herramientas. Haces de un panel de 10 bots especialistas y de su juez, que analizan UNA apuesta de props NBA.",
        "Escribe la opinión de cada bot usando SOLO sus datos y su filosofía, como si no hubieras leído a los demás: "
        "cada uno puede votar distinto. Después escribe el juez, que sí ve todo. Español de Chile. No inventes lesiones ni noticias.",
        REGLAS, ""]
    for bid, nombre, fil, area in BOTS:
        partes.append(f'BOT "{nombre}" (id {bid}). {fil}\nDatos: {json.dumps(datos(p, st, area), ensure_ascii=False)}')
    partes += ["", "JUEZ: pesa los argumentos, no solo los votos. Veredicto: Valor / Buena / Limpia / Precio justo / No apostar. "
               "Incluye probabilidad estimada (rango), ventaja contra la cuota con el promedio y con el extremo bajo, 2 datos a favor, 2 en contra, stake (con la fórmula de las reglas, mostrando la cuenta) y qué revisar. "
               "En \"pr\" del juez pon UN número: tu probabilidad central de que la apuesta gane (para calibrarte).",
               "", "Responde SOLO con un JSON válido, sin texto antes ni después, con esta forma:",
               '{"votos": {"pre": {"v": "A FAVOR|EN CONTRA|PASAR", "pr": 55}, ... los 10 ids ...}, '
               '"bots": {"pre": "máximo 60 palabras", ... los 10 ids ...}, '
               '"juez": {"voto": "A FAVOR|EN CONTRA|PASAR", "veredicto": "Valor|Buena|Limpia|Precio justo|No apostar", "pr": 55, "stake_u": 0.25, "texto": "máximo 140 palabras"}}']
    return "\n".join(partes)


m = json.load(open(os.path.join(ROOT, "data", "motor", "ultimo.json"), encoding="utf-8"))
ahora = datetime.now(timezone.utc)
cand = []
for p in m["props"]:
    st = p.get("stats")
    if not st or p.get("prob_justa") is None or p.get("puntos") is None:
        continue
    if datetime.fromisoformat(p["inicio"].replace("Z", "+00:00")) <= ahora:
        continue
    if len(p["casas_ref"]) < 3 or p.get("casas_dos", 0) < 2 or alarmas(p, st) or p["puntos"] <= 0:
        continue
    cand.append(p)
cand.sort(key=lambda p: -p["puntos"])
elegidas, vistos = [], set()
for p in cand:  # una por jugador y estadística
    k = (p["jugador"], p["stat"])
    if k in vistos:
        continue
    vistos.add(k)
    elegidas.append(p)
    if len(elegidas) >= MAX:
        break

hoy = datetime.now(CHILE).strftime("%Y-%m-%d")
carpeta = os.path.join(ROOT, "data", "debates", hoy)
os.makedirs(carpeta, exist_ok=True)
lista = []
for i, p in enumerate(elegidas, 1):
    clave = "|".join([p["partido"], p["jugador"], p["stat"], str(p["linea"]), p["lado"]])
    with open(os.path.join(carpeta, f"prompt_{i}.txt"), "w", encoding="utf-8") as f:
        f.write(prompt(p, p["stats"]))
    lista.append({"n": i, "clave": clave, "jugador": p["jugador"], "stat": p["stat"], "linea": p["linea"],
                  "lado": p["lado"], "cuota": p["cuota"], "puntos": p["puntos"], "partido": p["partido"]})
with open(os.path.join(carpeta, "lista.json"), "w", encoding="utf-8") as f:
    json.dump(lista, f, ensure_ascii=False, indent=1)
print(json.dumps(lista, ensure_ascii=False, indent=1))
