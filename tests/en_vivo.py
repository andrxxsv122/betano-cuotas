"""Consultas GRATUITAS en vivo: cartelera de ESPN, uso de Apify y saldo de The Odds API. No guarda nada ni imprime datos de cuenta."""
import json
import os
import sys
import urllib.request
from datetime import date, datetime, timedelta

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "scripts"))
import calendario as CAL
import presupuesto as PRE

hoy = datetime.now(CAL.SCL).date()
ps = CAL.bajar(hoy - timedelta(days=3), hoy + timedelta(days=35))
assert ps, "ESPN sin datos"
print("Cartelera:", {(hoy + timedelta(days=i)).isoformat(): len(CAL.de_jornada(ps, (hoy + timedelta(days=i)).isoformat())) for i in range(-2, 12)})
u = PRE.uso_apify()
print("Apify:", u)
with urllib.request.urlopen("https://api.the-odds-api.com/v4/sports?apiKey=" + os.environ["ODDS_API_KEY"], timeout=30) as r:
    json.loads(r.read())
    saldo, costo = int(float(r.headers["x-requests-remaining"])), r.headers.get("x-requests-last")
print("The Odds API: saldo", saldo, "· costo de esta consulta", costo)
for i in range(0, 11):
    d = hoy + timedelta(days=i)
    n = len(CAL.de_jornada(ps, d.isoformat()))
    if not n:
        print(d, "sin partidos"); continue
    if d.month != hoy.month:
        break
    ref = PRE.partidos_con_referencia(saldo, d, ps, n)
    bet = PRE.eventos_apify(u["usado"], u["limite"], date.fromisoformat(u["fin"]), d, ps, n, PRE.COSTO_APIFY) if u else PRE.EVENTOS_SIN_DATO
    print(d, "cartelera", n, "· Betano", bet, "· con referencia", ref)
    saldo -= ref * (PRE.COSTO_REF + PRE.COSTO_CIERRE)
    if u: u["usado"] += bet * PRE.COSTO_APIFY * PRE.FACTOR_CIERRE_APIFY
