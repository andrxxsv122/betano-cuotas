import pandas as p,numpy as np,glob
a=p.read_csv('corrida/predicciones.csv').merge(p.read_csv('datos/cierre.csv'),on='id',validate='1:1')
b=p.read_csv(glob.glob('FINAL/m2/datos/walk*')[0]).rename(columns={'fecha_us':'fecha','juego':'partido','mercado':'stat'})
b['umbral']=np.ceil(b.linea).astype(int)
k=['fecha','partido','jugador','stat','tipo','lado','umbral','cuota']
d=a.merge(b[k+['M2','resultado']],on=k,validate='1:1')
assert (d.y==d.resultado).all()
print(len(d),len(b))
t=d[d.lado=='Más'].sort_values('tipo',ascending=False).drop_duplicates(['fecha','partido','jugador_id','stat','umbral']).copy()
print(len(t),t.groupby(['fecha','partido']).ngroups)
cols=['m_aj','m05','m20','mezcla','M2','sim']
for w in [.1,.2,.25,.5,.75]:
 c='peso'+str(w);cols.append(c);t[c]=w*t.sim+(1-w)*t.m_aj
e=t[cols].sub(t.y,axis=0)**2
g=e.groupby(t.fecha).mean()
g.to_csv('fechas.csv')
print(g.index)
for m in [e,g.iloc[:5],g.iloc[5:]]:
 print(m.mean().round(7).to_dict())
for c in ['M2','mezcla']:
 v=g[c]-g.m_aj
 print(c,(v<0).sum(),np.percentile(np.random.default_rng(42).choice(v,(10000,len(v))).mean(1),[2.5,97.5]))
u=a[a.lado=="Menos"].merge(d[d.tipo=="ou"][[*k[:5],"umbral","M2","y"]],on=k[:5]+["umbral"],validate="1:1",suffixes=("","_mas"))
assert (u.y+u.y_mas==1).all()
u.M2=1-u.M2
d=p.concat([d,u],ignore_index=True)
rows=[]
for name,z in d[d.tipo=='ou'].groupby('lado'):
 for era,r in [('inicio',z[z.fecha<=g.index[4]]),('fin',z[z.fecha>g.index[4]])]:
  for c in cols[:6]:
   for f,x in [('todas',r),('ventaja6',r[r[c]>=1/r.cuota+.06])]:
    rows.append([name,era,c,f,len(x),x[c].mean(),x.y.mean(),(x.y*x.cuota-1).mean()])
    if name=='Menos' and f=='ventaja6':print(rows[-1])
p.DataFrame(rows,columns='lado tramo modelo filtro n estimado acierto retorno'.split()).to_csv('sesgo.csv',index=False)
