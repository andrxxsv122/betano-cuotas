"""Análisis de auditoría NBA 20/12/2026 (consolida los fragmentos ejecutados en el chat).
Entradas: props_sim_20261220.csv (sim.py) y bt/bt_base.csv (bt.py base). No modifica el motor.
Salidas: S.csv (filtros en cascada), lineas_777.csv, top30, sesgos por lado, cercanía en el backtest.
Ejecutar desde /home/claude/w:  PYTHONHASHSEED=0 python3 -B src/auditoria_analisis.py"""
import sys, numpy as np, pandas as pd
sys.path.insert(0, 'src')
pd.set_option('display.width', 250)

# ---- 1. Filtros en cascada sobre los 6.066 props simulados (mismo orden que el informe) ----
P = pd.read_csv('props_sim_20261220.csv')
if 'est' in P.columns: P = P.drop(columns=['est'])
S = P[P.p_sim.notna()].copy()
f = pd.Series('sin filtro', index=S.index)
f[S.al_crit.notna()] = '1 crítica (jugador Q/DTD)'
imp = S.al_imp.fillna('')
for lab, pat in [('2 baja nueva equipo', 'baja nueva'), ('3 compañero Q', 'compañero Q'),
                 ('4 cambio de minutos', 'cambio minutos'), ('5 cercanía (2+ al ras)', 'al ras')]:
    f[(f == 'sin filtro') & imp.str.contains(pat)] = lab
f[(f == 'sin filtro') & (S.n10 < 10)] = '6 menos de 10 partidos'
f[(f == 'sin filtro') & (S.ventaja_cons < 0.06)] = '7 sin ventaja cons ≥6pp (precio)'
S['filtro'] = f
print(S.filtro.value_counts().sort_index())
print('no exclusivo:', {k: int(imp.str.contains(k).sum()) for k in ['compañero Q', 'baja nueva', 'cambio minutos', 'al ras']})
S.to_csv('S.csv', index=False)

# ---- 2. Sesgo sim vs mercado por lado (hoy) ----
S['d'] = S.p_sim - S.m_aj
print(S.groupby(['tipo', 'lado']).agg(n=('d', 'size'), sim=('p_sim', 'mean'), mkt=('m_aj', 'mean'), dif=('d', 'mean')).round(3))
print('corr final~m_aj', round(np.corrcoef(S.final, S.m_aj)[0, 1], 3), 'umbral +6 inalcanzable:', int((S.techo < 0.06).sum()))

# ---- 3. Top 30 por probabilidad final sin filtros (diagnóstico) ----
top = S.sort_values(['final', 'cuota'], ascending=[False, False]).head(30)
top.to_csv('top30_probabilidad_diagnostico.csv', index=False)

# ---- 4. Las 777 líneas que pasaron los filtros deportivos ----
X = S[S.filtro.str.startswith('7')].copy()
print('777:', len(X), 'jugadores', X.jugador.nunique(), 'partidos', X.partido.nunique())
for u in [0.70, 0.75, 0.80, 0.85, 0.90]:
    print(u, 'final', int((X.final >= u).sum()), 'jug', X[X.final >= u].jugador.nunique(),
          'cons', int((X.final_cons >= u).sum()), 'sim', int((X.p_sim >= u).sum()))
X.to_csv('lineas_777.csv', index=False)

# ---- 5. Cercanía en el backtest (historia previa a cada fecha) ----
from bt import B
T = pd.read_csv('bt/bt_base.csv'); T = T[T.y.notna() & T.p_sim.notna()].copy()
T['roi'] = T.y * T.cuota - 1
T['grupo'] = np.where(T.tipo == 'hito', 'hito Más', T.tipo + ' ' + T.lado)
B2 = B[B.no_jugo == 0]; cache = {}
def hist(k, st, fch):
    if (k, st, fch) not in cache:
        cache[(k, st, fch)] = B2[(B2.k == k) & (B2.fecha < fch)][st].dropna().tail(10).values
    return cache[(k, st, fch)]
c = []; fr = []
for r in T[['k', 'stat', 'fecha', 'umbral', 'lado']].itertuples():
    v = hist(r.k, r.stat, r.fecha)
    if len(v) < 10: c.append(np.nan); fr.append(np.nan); continue
    c.append(((v >= r.umbral - 1) & (v <= r.umbral)).sum())
    fr.append(((v >= r.umbral) if r.lado == 'Más' else (v < r.umbral)).mean())
T['cerca'] = c; T['freq10'] = fr
x = T[T.cerca.notna()].copy(); x['cerca2'] = x.cerca >= 2
print(x.groupby(['grupo', 'cerca2']).apply(lambda z: pd.Series(dict(n=len(z), real=z.y.mean(), mkt=z.m_aj.mean(), roi=z.roi.mean())), include_groups=False).round(3))
z = x[(x.freq10 >= 0.9) & (x.cuota >= 1.3)]; print('freq10>=0.9 & cuota>=1.30:', len(z), round(z.y.mean(), 3), round(z.m_aj.mean(), 3), round(z.roi.mean(), 3))
