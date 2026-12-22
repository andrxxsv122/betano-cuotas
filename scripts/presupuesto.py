"""Reparto de los cupos GRATUITOS de Apify y The Odds API (desde el 22/12/2026).

Nunca cambia qué mercados usa el motor (siguen los 6 principales + 3 alternativos: quitarlos cambiaría la
probabilidad justa). Lo único que decide es CUÁNTOS partidos se piden cada día y, si no alcanza para todos,
CUÁLES reciben referencia externa. La elección es un sorteo reproducible (sha256 de fecha y equipos), fijado antes
de ver cuotas o resultados, para no sesgar la muestra.

  python scripts/presupuesto.py apify   -> consulta gratis el uso real de Apify e imprime/exporta MAX_EVENTOS
"""
import csv
import hashlib
import json
import os
import statistics
import sys
import urllib.error
import urllib.request
from datetime import date, datetime, timedelta, timezone

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import calendario as CAL  # noqa: E402

ROOT = CAL.ROOT
CONSUMO = os.path.join(ROOT, "data", "operacion", "consumo.csv")
CONSUMO_COLS = ["hora", "servicio", "tarea", "unidades", "gasto", "saldo", "limite", "reinicio", "run_id"]
COSTO_REF = 9          # créditos por partido en la corrida diaria (6 mercados + 3 alternativos)
COSTO_CIERRE = 1       # créditos esperados de cierre por partido con referencia (solo mercados con selección)
RESERVA_REF = 20
COSTO_APIFY = 0.020    # US$ por partido completo: uso real del 17 al 21/12 (US$1,19 / ~60 partidos); luego se usa lo medido
CIERRES_DIA = 1        # partidos de cierre por jornada que se reservan en Apify
RESERVA_APIFY = 0.30   # US$
TOPE_EVENTOS = 15
EVENTOS_SIN_DATO = 6   # valor histórico de config.json si no se puede leer el uso real


def dias_con_partidos(partidos, desde, hasta):
    """Jornadas con partidos en [desde, hasta). Sin cartelera, todos los días calendario (conservador)."""
    n = max(1, (hasta - desde).days)
    js = {CAL.jornada(p["inicio"]) for p in partidos}
    dias = [d for d in ((desde + timedelta(days=i)).isoformat() for i in range(n)) if d in js]
    return max(1, len(dias) if js else n)


def cupo_hoy(total, partidos, desde, hasta, n_hoy):
    """Reparte `total` partidos entre las jornadas que quedan: los días chicos no desperdician cupo y lo que ahorran
    pasa a los días grandes. Busca el tope diario K más alto con suma(min(cartelera, K)) <= total."""
    if total <= 0 or n_hoy <= 0:
        return 0
    n = max(1, (hasta - desde).days)
    por_dia = {}
    for p in partidos:
        por_dia[CAL.jornada(p["inicio"])] = por_dia.get(CAL.jornada(p["inicio"]), 0) + 1
    if por_dia:
        dias = [por_dia.get((desde + timedelta(days=i)).isoformat(), 0) for i in range(1, n)]
    else:
        dias = [8] * (n - 1)  # sin cartelera: supuesto conservador
    dias.append(n_hoy)
    k = 0
    while k < max(dias) and sum(min(g, k + 1) for g in dias) <= total:
        k += 1
    sobra = total - sum(min(g, k) for g in dias)
    return min(n_hoy, max(1, k + (1 if sobra >= 1 else 0)))


def fin_de_mes(hoy):
    return date(hoy.year + (hoy.month == 12), hoy.month % 12 + 1, 1)


def partidos_con_referencia(saldo, hoy, partidos, elegibles):
    """Cuántos partidos reciben referencia hoy: el saldo se reparte por igual entre las jornadas que quedan del mes."""
    if saldo is None or elegibles <= 0:
        return 0
    caben = max(0, saldo - RESERVA_REF) // (COSTO_REF + COSTO_CIERRE)
    return cupo_hoy(caben, partidos, hoy, fin_de_mes(hoy), elegibles)


def sorteo(fecha, local, visita):
    return hashlib.sha256(f"ref-v1|{fecha}|{(local or '').lower()}|{(visita or '').lower()}".encode()).hexdigest()


def eventos_apify(usado, limite, fin_ciclo, hoy, partidos, n_hoy, costo):
    """Tope de partidos a pedir a Betano hoy. 0 = sin cupo."""
    fin = max(fin_ciclo, hoy + timedelta(days=1))
    libre = limite - usado - RESERVA_APIFY
    if libre < costo:
        return 0
    total = int((libre - CIERRES_DIA * costo * dias_con_partidos(partidos, hoy, fin)) / costo)
    return min(TOPE_EVENTOS, max(1, cupo_hoy(total, partidos, hoy, fin, n_hoy or TOPE_EVENTOS)))


def leer_consumo(ruta=CONSUMO):
    return list(csv.DictReader(open(ruta, encoding="utf-8"))) if os.path.exists(ruta) else []


def costo_medido(filas):
    """Mediana del gasto real por partido en las últimas corridas medidas (Apify); si no hay 3, el estimado."""
    xs = [float(f["gasto"]) / float(f["unidades"]) for f in filas
          if f["servicio"] == "apify" and f["gasto"] not in ("", None) and float(f["unidades"] or 0) > 0 and float(f["gasto"]) > 0]
    return statistics.median(xs[-10:]) if len(xs) >= 3 else COSTO_APIFY


def anotar(**kv):
    os.makedirs(os.path.dirname(CONSUMO), exist_ok=True)
    nuevo = not os.path.exists(CONSUMO)
    kv.setdefault("hora", datetime.now(CAL.SCL).isoformat(timespec="seconds"))
    kv.setdefault("run_id", os.environ.get("RUN_ID", ""))
    with open(CONSUMO, "a", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=CONSUMO_COLS, restval="")
        if nuevo:
            w.writeheader()
        w.writerow(kv)


def uso_apify():
    """Uso real del ciclo (consulta gratuita). Devuelve dict o None. No imprime datos de la cuenta."""
    tok = os.environ.get("APIFY_TOKEN")
    if not tok:
        return None
    try:
        req = urllib.request.Request("https://api.apify.com/v2/users/me/limits", headers={"Authorization": f"Bearer {tok}"})
        with urllib.request.urlopen(req, timeout=30) as r:
            d = json.loads(r.read())["data"]
        return {"usado": float(d["current"]["monthlyUsageUsd"]), "limite": float(d["limits"]["maxMonthlyUsageUsd"]),
                "fin": d["monthlyUsageCycle"]["endAt"][:10]}
    except (urllib.error.URLError, KeyError, ValueError, TypeError, OSError) as e:
        print(f"::warning::No se pudo leer el uso de Apify ({type(e).__name__})")
        return None


def medir():
    """Después de una captura: anota partidos y gasto real de Apify (la consulta es gratis)."""
    antes, u = os.environ.get("APIFY_USADO_ANTES"), uso_apify()
    try:
        n = len(json.load(open(os.path.join(ROOT, "data", "ultimo_nba.json"), encoding="utf-8")).get("partidos", []))
    except (OSError, json.JSONDecodeError):
        n = 0
    gasto = round(u["usado"] - float(antes), 5) if u and antes else ""
    anotar(servicio="apify", tarea=os.environ.get("TAREA", ""), unidades=n, gasto=gasto, saldo=round(u["limite"] - u["usado"], 4) if u else "",
           limite=u["limite"] if u else "", reinicio=u["fin"] if u else "")
    print(f"Apify: {n} partidos · gasto medido {gasto or 's/d'}")


def main():
    if sys.argv[1:] == ["medir"]:
        return medir()
    hoy = datetime.now(CAL.SCL).date()
    partidos = CAL.leer()
    n_hoy = len(CAL.de_jornada(partidos, hoy.isoformat()))
    u = uso_apify()
    if u is None:
        n, det = EVENTOS_SIN_DATO, "uso desconocido: se mantiene el tope histórico"
    else:
        c = costo_medido(leer_consumo())
        n = eventos_apify(u["usado"], u["limite"], date.fromisoformat(u["fin"]), hoy, partidos, n_hoy, c)
        det = f"usado US${u['usado']:.2f} de US${u['limite']:.2f}, ciclo hasta {u['fin']}, costo por partido US${c:.4f}"
    print(f"Apify: {det} · cartelera hoy {n_hoy} · se piden hasta {n} partidos")
    if os.environ.get("GITHUB_ENV"):
        with open(os.environ["GITHUB_ENV"], "a") as f:
            f.write(f"MAX_EVENTOS={n}\n")
            if u:
                f.write(f"APIFY_USADO_ANTES={u['usado']}\n")


if __name__ == "__main__":
    main()
