"""Comprobaciones del control 2.2 §2 (sin exenciones por nombre). Sale con error si alguna falla."""
import sys, re, pandas as pd
sys.path.insert(0,'/home/claude/v2_2/codigo_19-12'); import os; os.chdir('/home/claude/v2_2/codigo_19-12')
from alarmas_v2_2 import estados
ok=True; res=[]
# 1) el código nuevo no contiene la lista de exención ni nombres de Jokic/Murray
src=open('alarmas_v2_2.py').read()
c1=('JOKMUR' not in src) and not re.search(r'Jokic|Murray',src); res.append(('1. alarmas_v2_2.py sin JOKMUR ni nombres Jokic/Murray',c1)); ok&=c1
# 2) código histórico sin exenciones por nombre
hist=''.join(open(f'/home/claude/v2_2/codigo_historico/{f}').read() for f in os.listdir('/home/claude/v2_2/codigo_historico') if f.endswith('.py'))
c2=('JOKMUR' not in hist) and not re.search(r'Jokic|Murray',hist); res.append(('2. código histórico (backtest/evaluar/retorno) sin exenciones por nombre',c2)); ok&=c2
# 3) invariancia: renombrar a Jokic y Murray no cambia ningún estado
En=pd.read_pickle('E_new.pkl'); S1=estados(En,8,'estricta',True)
E2=En.copy(); E2['player']=E2.player.replace({'Nikola Jokic':'JUGADOR_X','Jamal Murray':'JUGADOR_Y'}); S2=estados(E2,8,'estricta',True)
c3=(S1.estado.values==S2.estado.values).all(); res.append(('3. estados idénticos al renombrar a Jokic y Murray',bool(c3))); ok&=bool(c3)
# 4) todas las líneas de DEN no críticas llevan alarma de equipo en la versión estricta
den=S1[(S1.team=='DEN')&(S1.estado!='crítica')]
c4=den.alarmas.apply(lambda a: any(x.startswith('equipo DEN') for x in a)).all(); res.append((f'4. {len(den)} líneas DEN no críticas con alarma de equipo',bool(c4))); ok&=bool(c4)
# 5) ninguna línea de Jokic o Murray queda limpia
jm=S1[S1.player.isin(['Nikola Jokic','Jamal Murray'])]
c5=(jm.estado!='limpia').all(); res.append((f'5. {len(jm)} líneas de Jokic/Murray, ninguna limpia',bool(c5))); ok&=bool(c5)
for t,v in res: print('OK ' if v else 'FALLA ',t)
sys.exit(0 if ok else 1)
