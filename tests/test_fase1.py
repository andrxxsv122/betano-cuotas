"""Verificación independiente del paquete Fase 1 (sin red, en carpeta temporal). No modifica el piloto ni los registros.
Ejecutar desde la raíz:  python3 -B tests/test_fase1.py
"""
import os, shutil, subprocess, sys, tempfile
import numpy as np, pandas as pd
RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
F1 = os.path.join(RAIZ, 'paquetes', 'fase1_m2'); E2 = os.path.join(RAIZ, 'paquetes', 'nba_exp2_contexto')
M = os.path.join(RAIZ, 'paquetes', 'final_v2_2_m2', 'FINAL', 'm2')
sys.path.insert(0, os.path.join(M, 'm2_nba')); import m2
RES = []


def ok(n, c):
    RES.append((n, bool(c))); print(('OK    ' if c else 'FALLA ') + n)


def sha(p):
    import hashlib; return hashlib.sha256(open(p, 'rb').read()).hexdigest()


ts = lambda s: pd.to_datetime(s, utc=True, format='mixed')

# 1-2. copias compartidas idénticas a las del paquete FINAL
ok('1. walkforward_v1_1_predicciones.csv idéntico al de FINAL', sha(os.path.join(F1, 'FINAL/m2/datos/walkforward_v1_1_predicciones.csv')) == sha(os.path.join(M, 'datos/walkforward_v1_1_predicciones.csv')))
ok('2. protocolo M2 idéntico (3e9e2eb7…)', sha(os.path.join(F1, 'FINAL/m2/PROTOCOLO_M2_CONGELADO.md')) == sha(os.path.join(M, 'PROTOCOLO_M2_CONGELADO.md')) == '3e9e2eb77bba3f24fbe9b5082759264993b2ec56a1f01fdd5fcb100feab1214e')

# 3-4. reconstrucción de preparar2.py y de comparar.py en una carpeta temporal
td = tempfile.mkdtemp()
for x in ['corrida', 'datos', 'FINAL']:
    shutil.copytree(os.path.join(F1, x), os.path.join(td, x))
os.makedirs(os.path.join(td, 'fase2')); shutil.copy(os.path.join(E2, 'preparar2.py'), td); shutil.copy(os.path.join(F1, 'comparar.py'), td)
r = subprocess.run([sys.executable, '-B', 'preparar2.py'], cwd=td, capture_output=True, text=True)
ok(f"3. preparar2.py reproduce base.csv byte a byte ({r.stdout.split()[0] if r.stdout else '?'} filas)", r.returncode == 0 and sha(os.path.join(td, 'fase2/base.csv')) == sha(os.path.join(E2, 'base.csv')))
r = subprocess.run([sys.executable, '-B', 'comparar.py'], cwd=td, capture_output=True, text=True)
ok('4. comparar.py reproduce fechas.csv y sesgo.csv byte a byte', r.returncode == 0 and all(sha(os.path.join(td, f)) == sha(os.path.join(F1, f)) for f in ['fechas.csv', 'sesgo.csv']))

# 5. las 9.278 p M2 del piloto = base.csv = walk-forward
t = pd.read_csv(os.path.join(E2, 'base.csv')); pr = pd.read_csv(os.path.join(E2, 'prueba.csv'))
q = pr.merge(t[['id', 'M2']], on='id', suffixes=('', '_b'), validate='1:1')
ok(f'5. M2 del piloto (prueba.csv) = base.csv en {int((q.M2 == q.M2_b).sum())}/{len(pr)}', len(pr) == 9278 and (q.M2 == q.M2_b).all())

# 6-7. recálculo independiente de M2 con el código congelado, entrenando solo con fechas anteriores
A = pd.read_csv(os.path.join(M, 'datos/entrenamiento_m2_2026-11-30_a_2026-12-18.csv'))
fuga = []; difs = []
for d, x in t.groupby('fecha'):
    mod = m2.ajustar(A, d); fuga.append(max(mod['fechas']) < d)
    p = np.array([m2.p_mas(mod, tp, ma) for tp, ma in zip(x.tipo, x.m_aj)])
    difs.append(pd.DataFrame(dict(id=x.id.values, fecha=d, partido=x.partido.values, dif=np.abs(p - x.M2.values))))
D = pd.concat(difs); bad = D[D.dif > 1e-12]
ok('6. cada fecha entrena M2 solo con fechas anteriores', all(fuga))
ok(f'7. M2 recalculado = base en {len(D) - len(bad)}/{len(D)}; difieren {len(bad)} filas del 15/12 (CLE–SAS y POR–DEN)',
   len(bad) == 32 and set(bad.fecha) == {'2026-12-15'} and set(bad.partido) == {'Cleveland Cavaliers - San Antonio Spurs', 'Portland Trail Blazers - Denver Nuggets'})
# 8. causa: el entrenamiento/walk-forward usó el corte 20:13 y la corrida el de 20:05 (ambos antes del inicio)
ca = A[(A.fecha_us == '2026-12-15')].groupby('juego').corte.first(); cb = t[t.fecha == '2026-12-15'].groupby('partido').corte.first()
ok('8. causa de las 32 diferencias: cortes distintos (20:13 en M2, 20:05 en la corrida), ambos previos al inicio',
   all(ts(pd.Series([ca[g]]))[0] > ts(pd.Series([cb[g]]))[0] for g in set(bad.partido)))

# 9-12. controles de fuga temporal
ok('9. entrenamiento M2: todos los cortes anteriores al inicio', (ts(A.corte) < ts(A.inicio)).all())
c = pd.read_csv(os.path.join(F1, 'corrida/predicciones.csv'))
ok('10. corrida Fase 1: todos los cortes anteriores al inicio y historial hasta el día anterior', (ts(c.corte) < ts(c.inicio)).all() and (c.antes == c.fecha).all())
B = pd.read_csv(os.path.join(E2, 'box.csv'))
for n_, cc in dict(ra='reb ast', pr='pts reb', pa='pts ast', sb='rob tap').items():
    B[n_] = B[cc.split()].sum(axis=1)
B = B.sort_values('fecha', kind='stable'); G = {k: v for k, v in B[B.no_jugo == 0].groupby('jugador_id')}
okc = 0
for r_ in t.itertuples():
    h = G.get(r_.jugador_id); h = h[h.fecha < r_.fecha] if h is not None else None
    v = h[r_.stat].tail(10).values if h is not None else np.array([])
    okc += int(((v >= r_.umbral - 1) & (v <= r_.umbral)).sum()) == r_.cerca_codigo
ok(f'11. cerca_codigo se reconstruye solo con partidos anteriores ({okc}/{len(t)})', okc == len(t))
src = open(os.path.join(RAIZ, 'paquetes/final_v2_2_m2/FINAL/nba_v2_2/codigo_historico/backtest.py')).read()
ok('12. el generador del entrenamiento filtra box scores con fecha < día (assert de fuga presente)', 'Dprev=B[B.fecha<fu]' in src and 'assert Dprev.fecha.max()<fu' in src)

# 13. etiquetas = box score del mismo partido
ci = pd.read_csv(os.path.join(F1, 'datos/cierre.csv'))
m = t.merge(B[['fecha', 'jugador_id', 'pts', 'reb', 'ast', 'triples', 'rob', 'tap', 'perd', 'pra', 'ra', 'pr', 'pa', 'sb']], on=['fecha', 'jugador_id'], how='left')
vb = np.array([getattr(x, x.stat) for x in m.itertuples()])
ok('13. valores y resultados del piloto = box score', (vb == m.valor.values).all() and (((m.valor >= m.umbral) * 1) == m.y).all())

shutil.rmtree(td, ignore_errors=True)
print(f'{sum(c_ for _, c_ in RES)}/{len(RES)} pruebas OK'); sys.exit(0 if all(c_ for _, c_ in RES) else 1)
