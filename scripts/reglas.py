"""Fuente única de verdad de las reglas del Prop Lab (v2 congelada desde el 11/12/2026).

Motor, registro, panel (vía datos.json) y debates usan SOLO estas funciones. Ningún otro archivo
debe recalcular clases ni alarmas. La lógica es una copia exacta de registro.alarmas()/clase() de v2:
cambiarla exige una versión nueva (v3) y contar desde cero (REGLAS_PROP_LAB.md).

Notas de v2 que se conservan a propósito (no se corrigen para no alterar la prueba):
  - "Buena" no tiene tope superior en el código: 6+ pts sin 6+ en el extremo bajo queda como "buena".
  - "Valor" exige 6+ con el promedio y con el extremo bajo.
"""
from datetime import date, datetime, timedelta, timezone

VERSION_REGLAS = "v2-2026-12-11"
CHILE = timezone(timedelta(hours=-3))
CLASES = ("valor", "buena", "limpia", "leve", "sin ventaja", "sin referencia")
RECOMENDABLES = ("valor", "buena", "limpia")


def frac(t):
    if not t:
        return None
    a, b = str(t).split("/")
    return int(a) / int(b) if int(b) else None


def alarmas(p, st, hoy=None):
    """Lista de alarmas de una prop del motor (p) con sus estadísticas (st). `hoy`: fecha de Chile del cálculo."""
    st = st or {}
    hoy = hoy or datetime.now(CHILE).date()
    a = []
    l10 = frac(st.get("L10"))
    if l10 is not None and l10 < 0.5:
        a.append("racha L10 en contra")
    if 0 < len(p.get("casas_ref") or []) < 3:
        a.append("pocas casas")
    if p.get("prob_justa") is not None and (p.get("casas_dos") or 0) < 2:
        a.append("precio estimado")
    if p.get("lesion"):
        a.append(f"en reporte de lesiones: {p['lesion']}")
    if p.get("bajas_nuevas"):
        a.append("posible cambio de rol: " + ", ".join(p["bajas_nuevas"]))
    if (p.get("historial_betano") or {}).get("caro") and (p.get("prob_justa") is None or (p.get("puntos") or 0) <= 0):
        a.append("mercado caro en Betano (historial)")
    if st.get("min5") is not None and st["min5"] < 18:
        a.append("pocos minutos")
    try:
        dias = (hoy - datetime.fromisoformat(st["ultimo_partido"]).date()).days
        if dias > 6:
            a.append(f"sin jugar {dias} dias")
    except Exception:  # noqa: BLE001
        pass
    return a


def clase(p, al):
    if p.get("puntos") is None:
        return "sin referencia"
    if p["puntos"] >= 6 and (p.get("puntos_bajo") or -99) >= 6 and len(p["casas_ref"]) >= 3 and not al:
        return "valor"
    if p["puntos"] >= 2 and len(p["casas_ref"]) >= 3 and not al:
        return "buena"
    if p["puntos"] > 0 and len(p["casas_ref"]) >= 3 and not al:
        return "limpia"
    return "leve" if p["puntos"] > 0 else "sin ventaja"


def evaluar(p, hoy=None):
    """(alarmas, clase) de una prop del motor."""
    al = alarmas(p, p.get("stats"), hoy)
    return al, clase(p, al)


def ref_tipo(casas, casas_dos):
    """Calidad de la probabilidad EXTERNA (la cuota de Betano siempre es observada):
    observada = 2+ casas con los dos lados; estimada = hay referencia pero menos de 2 casas con los dos lados
    (el lado que falta se reconstruye con un margen supuesto)."""
    casas = int(casas or 0)
    casas_dos = int(casas_dos or 0)
    if casas == 0:
        return "sin referencia"
    return "observada" if casas_dos >= 2 else "estimada"


# Texto de reglas para el juez y los bots (panel y debates de la tarea leen este mismo texto).
TEXTO_JUEZ = (
    'Reglas del usuario (v2, iguales a las del motor): "Valor" = 6+ puntos de ventaja con el promedio Y 6+ con el extremo bajo '
    '(puntos_ventaja_extremo_bajo, la casa más pesimista), 3+ casas (2+ con los dos lados), sin alarmas, hasta 1 u. '
    '"Buena" (en prueba) = 2 a 6 puntos con el PROMEDIO (puntos_ventaja), 3+ casas (2+ con los dos lados), sin alarmas, solo simple, hasta 0,5 u. '
    '"Limpia" (en prueba) = más de 0 y menos de 2 puntos con el PROMEDIO, mismas condiciones, solo simple, hasta 0,25 u. '
    'El extremo bajo NO define Buena ni Limpia: si es negativo es un dato en contra que pesas, no una exclusión automática. '
    'La clase que trae la ficha ("clase_motor") la calculó el motor y está congelada: no la recalcules. '
    'Usa los puntos que vienen en los datos; no los recalcules. Con cualquier alarma, máximo "Precio justo" y fuera de combinadas. '
    'Muestra los datos en contra; no presentes posibilidades como certezas. '
    'Stake: p = extremo bajo de TU rango de probabilidad; Kelly = (p × cuota − 1) / (cuota − 1); stake en u = (Kelly / 4) / 0,02 '
    '(1 u = 2 % de la banca), redondeado a 0,05 u, 0 si es negativo, con el tope de la categoría.')


def hoy_chile():
    return datetime.now(CHILE).date()


def a_fecha(x):
    if isinstance(x, date):
        return x
    return datetime.fromisoformat(str(x)).date()
