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
t.to_csv('fase2/base.csv',index=False)
