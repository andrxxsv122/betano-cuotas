"""Métricas preespecificadas de la comparación histórica (sin optimizar umbrales)."""
import numpy as np, pandas as pd, json, sys
A=pd.read_csv(sys.argv[1] if len(sys.argv)>1 else 'work/auditoria_historica_lineas.csv')
rep={}
n_all=len(A); A=A[A.jugo & A.resultado.notna()].copy(); A['resultado']=A.resultado.astype(int)
rep['lineas_total']=n_all; rep['lineas_anuladas_no_jugo']=n_all-len(A)
# ---- alarmas (solo con datos previos al corte) ----
low_strict=((A.tipo=='ou')&(A.linea==0.5))|((A.tipo=='hito')&(A.linea==1))
A['al_cerca_orig']=A.cerca10>=2
A['al_cerca_estr']=(A.cerca10>=2)&~low_strict
A['al_equipo_proxy']=A.ausentes_proxy.fillna('').str.len()>0
CONF={
 'A_base':dict(m='base',cerca='al_cerca_orig',noest=False,equipo=None),
 'B_ceros':dict(m='ceros',cerca='al_cerca_orig',noest=True,equipo=None),
 'C_ceros_cerca05':dict(m='ceros',cerca='al_cerca_estr',noest=True,equipo=None),
 'D_ceros_rol_n3':dict(m='ceros_rol',cerca='al_cerca_estr',noest=True,equipo=3),
 'E_ceros_rol_n8':dict(m='ceros_rol',cerca='al_cerca_estr',noest=True,equipo=8),
}
def alarm(c):
    al=A[c['cerca']].copy()
    if c['noest']: al|=A[f"noest_{c['m']}"]
    if c['equipo']: al|=A.al_equipo_proxy & (A[f"ncomp_{c['m']}"]<c['equipo'])
    return al
# ---- Brier en pares comunes: filas sin NO ESTIMABLE en ninguna variante; O/U solo lado Más ----
common=A[~A.noest_ceros & ~A.noest_ceros_rol & ((A.tipo=='hito')|(A.lado=='Más'))]
rep['pares_comunes_brier']=len(common); rep['excluidas_no_estimable']=int((A.noest_ceros|A.noest_ceros_rol).sum())
def brier(p,y): return float(np.mean((p-y)**2))
def ll(p,y): p=np.clip(p,1e-4,1-1e-4); return float(-np.mean(y*np.log(p)+(1-y)*np.log(1-p)))
B={}
for col in ['mercado_aj','sim_base','sim_ceros','sim_ceros_rol','final_base','final_ceros','final_ceros_rol']:
    B[col]=dict(brier=round(brier(common[col],common.resultado),5),logloss=round(ll(common[col],common.resultado),5),p_media=round(common[col].mean(),4))
B['tasa_real']=round(common.resultado.mean(),4); rep['brier_pares_comunes']=B
# IC bootstrap por juego (cluster) para diferencias de Brier
common=common.assign(gid=common.juego+'|'+common.fecha_us); rng=np.random.default_rng(1); games=common.gid.unique()
def diff(a,b,df): return np.mean((df[a]-df.resultado)**2)-np.mean((df[b]-df.resultado)**2)
g=dict(tuple(common.groupby('gid'))); bs={k:[] for k in ['final_ceros-final_base','final_ceros_rol-final_base','final_base-mercado_aj','final_ceros_rol-mercado_aj']}
for _ in range(1000):
    s=pd.concat([g[x] for x in rng.choice(games,len(games))])
    for k in bs: a,b=k.split('-'); bs[k].append(diff(a,b,s))
rep['ic95_diferencias_brier_por_juego']={k:[round(float(np.percentile(v,2.5)),5),round(float(np.mean(v)),5),round(float(np.percentile(v,97.5)),5)] for k,v in bs.items()}
# por fecha
pf=common.groupby('fecha_us').apply(lambda x: pd.Series(dict(n=len(x),juegos=x.juego.nunique(),brier_mercado=brier(x.mercado_aj,x.resultado),brier_base=brier(x.final_base,x.resultado),brier_ceros=brier(x.final_ceros,x.resultado),brier_ceros_rol=brier(x.final_ceros_rol,x.resultado))),include_groups=False)
pf['mejora_ceros_rol_vs_base']=pf.brier_base-pf.brier_ceros_rol
best=pf.mejora_ceros_rol_vs_base.idxmax(); rep['fecha_mas_favorable_(mayor_mejora_brier)']=best
c2=common[common.fecha_us!=best]
rep['brier_sin_fecha_mas_favorable']={k:round(brier(c2[k],c2.resultado),5) for k in ['mercado_aj','final_base','final_ceros','final_ceros_rol']}
pf.round(5).to_csv('work/brier_por_fecha.csv')
# ---- listas: >=72% y +6 conservador sin alarmas (todas las filas con resultado, ambos lados) ----
L={}; perdate=[]
for k,c in CONF.items():
    m=c['m']; al=alarm(c); est=~A[f'noest_{m}'] if c['noest'] else pd.Series(True,index=A.index)
    p72=(A[f'final_{m}']>=0.72)&est; p72c=p72&~al
    e6=((A[f'final_adv_{m}']-A.equilibrio)>=0.06)&est; e6c=e6&~al
    def summ(mask):
        x=A[mask]; 
        if len(x)==0: return dict(n=0)
        ret=float((x.resultado*(x.cuota-1)-(1-x.resultado)).sum())
        return dict(n=int(len(x)),juegos=int(x.juego.nunique()),fechas=int(x.fecha_us.nunique()),p_media=round(float(x[f'final_{m}'].mean()),4),equilibrio_medio=round(float(x.equilibrio.mean()),4),
                    aciertos=int(x.resultado.sum()),tasa=round(float(x.resultado.mean()),4),retorno_hipotetico_u=round(ret,2),brier=round(brier(x[f'final_{m}'],x.resultado),5))
    s72=summ(p72c); s6=summ(e6c)
    if s6.get('n',0)>0:
        x=A[e6c].copy(); x['r']=x.resultado*(x.cuota-1)-(1-x.resultado); bd=x.groupby('fecha_us').r.sum().idxmax()
        s6['sin_mejor_fecha']=summ(e6c&(A.fecha_us!=bd)); s6['mejor_fecha']=bd
    L[k]=dict(sin_alarma=int((~al&est).sum()),p72_todas=summ(p72),p72_sin_alarma=s72,e6_todas=summ(e6),e6_sin_alarma=s6)
    for f,x in A.groupby('fecha_us'):
        idx=x.index; perdate.append(dict(conf=k,fecha=f,lineas=len(x),sin_alarma=int((~al[idx]&est[idx]).sum()),p72_sin_alarma=int(p72c[idx].sum()),e6_sin_alarma=int(e6c[idx].sum())))
rep['listas']=L
pd.DataFrame(perdate).to_csv('work/recuentos_por_fecha.csv',index=False)
json.dump(rep,open('work/resumen_comparacion.json','w'),indent=1,ensure_ascii=False,default=str)
print(json.dumps(rep,indent=1,ensure_ascii=False,default=str))
