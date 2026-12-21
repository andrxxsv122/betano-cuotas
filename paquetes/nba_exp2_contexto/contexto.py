import pandas as pd, numpy as np
from scipy.special import expit,logit
from scipy.optimize import minimize
b=pd.read_csv('box.csv')
b=b[(b.no_jugo==0)&(b['min']>0)].sort_values('fecha')
t=pd.read_csv('base.csv')
assert (pd.to_datetime(t.corte,utc=True)<pd.to_datetime(t.inicio,utc=True)).all()
club=dict(zip('Atlanta Boston Brooklyn Charlotte Chicago Cleveland Dallas Denver Detroit Golden Houston Indiana Clippers Lakers Memphis Miami Milwaukee Minnesota Orleans York Oklahoma Orlando Philadelphia Phoenix Portland Sacramento Antonio Toronto Utah Washington'.split(),'ATL BOS BKN CHA CHI CLE DAL DEN DET GS HOU IND LAC LAL MEM MIA MIL MIN NO NY OKC ORL PHI PHX POR SAC SA TOR UTAH WSH'.split()))
def team(x):
 v=[club[w] for w in x.split() if w in club]
 assert len(v)==1
 return v[0]
for name,col in dict(ra='reb ast',pr='pts reb',pa='pts ast',sb='rob tap').items():b[name]=b[col.split()].sum(axis=1)
parts=[]
for day,x in t.groupby('fecha'):
 h=b[b.fecha<day]
 assert h.fecha.max()<day
 totals=h.groupby(['rival','partido_id'])[sorted(t.stat.unique())].sum()
 defense=totals.groupby(level=0).mean()/totals.mean()-1
 for (game,j),r in x.groupby(['partido','jugador_id']):
  a=h[h.jugador_id==j].tail(10)
  teams=set(map(team,game.split(' - ')))
  if len(a)<6 or a.equipo.iloc[-1] not in teams:continue
  opp=(teams-{a.equipo.iloc[-1]}).pop()
  minutes=a['min'].values
  m=(minutes.mean()+minutes[-3:].mean())/2
  z=r.copy()
  z['minutos']=(m-minutes.mean())/5
  z['rol']=a.titular.tail(3).mean()-a.titular.mean()
  z['descanso']=int((pd.Timestamp(day)-pd.Timestamp(a.fecha.max())).days==1)
  v=a[z.stat.tolist()].to_numpy().T
  sd=v.std(axis=1)+1
  z['produccion']=(v[:,-3:].sum(1)/minutes[-3:].sum()-v.sum(1)/minutes.sum())*m/sd
  z['margen']=(v.mean(1)-z.umbral+.5)/sd
  z['regularidad']=sd/(v.mean(1)+1)
  z['rival']=defense.loc[opp,z.stat].values
  z['cercania']=(z.cerca_codigo>=2).astype(int)
  parts.append(z)
d=pd.concat(parts).sort_values('id')
features=list(d.columns[-8:])
assert d[features].notna().all().all()
sets={k:[k] for k in features}
sets['conjunto']=features
sets['duo']=['rol','cercania']
dates=sorted(d.fecha.unique())
out=[]
for day in dates[5:]:
 tr=d[d.fecha<day]; test=d[d.fecha==day].copy()
 off=logit(tr.M2.values);y=tr.y.values
 for name,cols in sets.items():
  def X(q):return ((q[cols]-tr[cols].mean())/tr[cols].std().clip(lower=.01)).clip(-3,3).values
  x=X(tr)
  def loss(w):
   z=off+x@w
   return (np.logaddexp(0,z)-y*z).sum()+100*w@w,x.T@(expit(z)-y)+200*w
  fit=minimize(loss,np.zeros(len(cols)),jac=True,method='L-BFGS-B')
  assert fit.success
  test['v2_'+name]=expit(logit(test.M2)+X(test)@fit.x)
 out.append(test)
q=pd.concat(out)
cols=['M2','m_aj','mezcla']+['v2_'+x for x in sets]
e=q[cols].sub(q.y,axis=0)**2
g=e.groupby(q.fecha).mean()
s=pd.DataFrame({'Brier':e.mean(),'cambio_por_fecha':(g.sub(g.M2,axis=0)).mean(),'dias_mejor':g.lt(g.M2,axis=0).sum()})
print(len(t),len(d),len(q),q.groupby(['fecha','partido']).ngroups)
print(s.round(7))
s.to_csv('resumen.csv');g.to_csv('dias.csv')
q[['id','fecha','partido','jugador','stat','umbral','tipo','y']+cols].to_csv('prueba.csv',index=False)
e.groupby(q.tipo).mean().to_csv('tipos.csv')
print(e.groupby(q.tipo).mean()[['M2','v2_duo','v2_cercania','v2_rol']])
print(g[['M2','v2_duo']])
