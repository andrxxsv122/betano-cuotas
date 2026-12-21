"""Prueba fuera de muestra (walk-forward) de modelos de probabilidad NBA. Diseño fijado antes de correr.
Entrada: datos/auditoria_historica_lineas.csv (reconstrucción de la prueba 2.2; cortes anteriores al inicio).
- Filas válidas: jugó, con resultado, sin NO ESTIMABLE (ceros/ceros_rol).
- Equivalencias: hito N+ == Más (N-0.5) del mismo jugador/estadística/partido → se conserva una sola (O/U si existe).
- Error: un solo lado (hitos y O/U Más). Menos = 1 - p(Más) para la regla de precio.
- Fechas: 7 primeras de entrenamiento; pronóstico día por día en las 10 siguientes, reentrenando solo con días anteriores.
- Modelos: M0 mercado ajustado; M1 35% sim base + 65% mercado; M2 logística (L2, C=1) sobre logit(mercado);
  M3 logística (L2, C=1) sobre logit(mercado) y (sim base - mercado). M2/M3 se ajustan por separado para hitos y O/U.
- Regla exploratoria de precio (igual en todos): p central - 1/cuota >= 0,06; máx. 1 línea por jugador y partido (mayor diferencia).
Sin resultados del 19/12 (el archivo termina el 18/12)."""
import numpy as np, pandas as pd, json, sys
from sklearn.linear_model import LogisticRegression
rng=np.random.default_rng(20261219)
A=pd.read_csv('datos/auditoria_historica_lineas.csv')
ctrl={'filas_archivo':len(A),'fecha_max_archivo':A.fecha_us.max()}
assert A.fecha_us.max()<'2026-12-19'
A=A[A.jugo & A.resultado.notna()].copy(); ctrl['anuladas_excluidas']=ctrl['filas_archivo']-len(A)
ne=A.noest_ceros|A.noest_ceros_rol; ctrl['no_estimables_excluidas']=int(ne.sum()); A=A[~ne].copy()
A['resultado']=A.resultado.astype(int); A['gid']=A.juego+'|'+A.fecha_us
# evento equivalente (umbral entero de liquidación del lado Más)
A['umbral_mas']=np.where(A.tipo=='hito',A.linea,np.floor(A.linea)+1)
A['evento']=A.gid+'|'+A.jugador+'|'+A.mercado+'|'+A.umbral_mas.astype(int).astype(str)
# lado Más: hitos + O/U Más; si hay O/U Más y hito del mismo evento, se queda el O/U
mas=A[(A.tipo=='hito')|(A.lado=='Más')].copy(); mas['prio']=np.where(mas.tipo=='ou',0,1)
n_antes=len(mas); mas=mas.sort_values('prio').drop_duplicates('evento',keep='first'); ctrl['equivalencias_hito_ou_eliminadas']=n_antes-len(mas)
ctrl['filas_error_un_lado']=len(mas)
fechas=sorted(mas.fecha_us.unique()); train0=fechas[:7]; test=fechas[7:]
ctrl['fechas_entrenamiento_inicial']=train0; ctrl['fechas_prueba']=test
def logit(p): p=np.clip(p,1e-4,1-1e-4); return np.log(p/(1-p))
mas['x_m']=logit(mas.mercado_aj); mas['x_s']=mas.sim_base-mas.mercado_aj
mas['M0']=mas.mercado_aj; mas['M1']=0.35*mas.sim_base+0.65*mas.mercado_aj; mas['M2']=np.nan; mas['M3']=np.nan
coefs=[]
for d in test:
    prev=mas[mas.fecha_us<d]; today=mas.fecha_us==d
    assert prev.fecha_us.max()<d
    for t in ['hito','ou']:
        tr=prev[prev.tipo==t]; idx=today&(mas.tipo==t)
        if idx.sum()==0: continue
        for name,cols in [('M2',['x_m']),('M3',['x_m','x_s'])]:
            m=LogisticRegression(C=1.0,max_iter=1000).fit(tr[cols].values,tr.resultado.values)
            mas.loc[idx,name]=m.predict_proba(mas.loc[idx,cols].values)[:,1]
            coefs.append(dict(fecha=d,tipo=t,modelo=name,n_entreno=len(tr),intercepto=m.intercept_[0],**{f'coef_{c}':v for c,v in zip(cols,m.coef_[0])}))
pd.DataFrame(coefs).to_csv('salidas/coeficientes_por_dia.csv',index=False)
P=mas[mas.fecha_us.isin(test)].copy(); MODELS=['M0','M1','M2','M3']
P[['fecha_us','gid','juego','jugador','mercado','tipo','lado','linea','cuota','equilibrio','evento','resultado']+MODELS].to_csv('salidas/predicciones_fuera_de_muestra.csv',index=False)
# ---- métricas ----
def br(p,y): return float(np.mean((p-y)**2))
res={'controles':ctrl}
tab=[]
for t in ['todos','hito','ou']:
    x=P if t=='todos' else P[P.tipo==t]
    row={'tipo':t,'n':len(x),'partidos':x.gid.nunique(),'tasa_real':round(x.resultado.mean(),4)}
    for m in MODELS: row[f'brier_{m}']=round(br(x[m],x.resultado),5)
    g=x.groupby('gid'); G=list(g.groups); per={m:g.apply(lambda z: np.mean((z[m]-z.resultado)**2),include_groups=False) for m in MODELS}
    for m in ['M1','M2','M3']:
        dd=(per[m]-per['M0']).values; bs=[dd[rng.integers(0,len(dd),len(dd))].mean() for _ in range(2000)]
        row[f'dif_{m}_vs_M0']=round(dd.mean(),5); row[f'ic95_{m}_vs_M0']=[round(float(np.percentile(bs,2.5)),5),round(float(np.percentile(bs,97.5)),5)]
    dd=(per['M3']-per['M2']).values; bs=[dd[rng.integers(0,len(dd),len(dd))].mean() for _ in range(2000)]
    row['dif_M3_vs_M2']=round(dd.mean(),5); row['ic95_M3_vs_M2']=[round(float(np.percentile(bs,2.5)),5),round(float(np.percentile(bs,97.5)),5)]
    tab.append(row)
res['brier_fuera_de_muestra']=tab
dia=P.groupby('fecha_us').apply(lambda x: pd.Series({**{'n':len(x)},**{m:br(x[m],x.resultado) for m in MODELS}}),include_groups=False)
for m in ['M1','M2','M3']: dia[f'gana_{m}_a_M0']=dia[m]<dia['M0']
dia.round(5).to_csv('salidas/brier_por_dia.csv'); res['dias_ganados_a_M0']={m:int(dia[f'gana_{m}_a_M0'].sum()) for m in ['M1','M2','M3']}; res['dias_prueba']=len(dia)
cal=[]
for m in MODELS:
    for t in ['hito','ou']:
        x=P[P.tipo==t]; b=pd.cut(x[m],[0,.1,.2,.3,.4,.5,.6,.7,.8,.9,1.0])
        for k,z in x.groupby(b,observed=True): cal.append(dict(modelo=m,tipo=t,tramo=str(k),n=len(z),p_media=round(z[m].mean(),4),tasa_real=round(z.resultado.mean(),4)))
pd.DataFrame(cal).to_csv('salidas/calibracion_por_tramo.csv',index=False)
# ---- regla exploratoria de precio (ambos lados; Menos = 1 - p(Más)) ----
Ptest=A[A.fecha_us.isin(test)].copy()
Ptest['umbral_mas']=np.where(Ptest.tipo=='hito',Ptest.linea,np.floor(Ptest.linea)+1)
Ptest['evento']=Ptest.gid+'|'+Ptest.jugador+'|'+Ptest.mercado+'|'+Ptest.umbral_mas.astype(int).astype(str)
pm=P.set_index('evento')[MODELS]
Ptest=Ptest[Ptest.evento.isin(pm.index)].copy()
for m in MODELS:
    v=pm.loc[Ptest.evento,m].values; Ptest[m]=np.where(Ptest.lado=='Menos',1-v,v)
Ptest=Ptest.drop_duplicates(subset=['gid','jugador','mercado','tipo','lado','linea'])
low=((Ptest.tipo=='ou')&(Ptest.linea==0.5))|((Ptest.tipo=='hito')&(Ptest.linea==1))
Ptest['alarma_reproducible']=((Ptest.cerca10>=2)&~low)|(Ptest.ausentes_proxy.fillna('').str.len()>0)
precio=[]; porfecha=[]
for m in MODELS:
    for filtro in ['sin filtro de alarmas','sin alarmas reproducibles']:
        x=Ptest.copy(); x['dif']=x[m]-x.equilibrio
        if filtro!='sin filtro de alarmas': x=x[~x.alarma_reproducible]
        x=x[x.dif>=0.06].sort_values('dif',ascending=False).drop_duplicates(['gid','jugador'])
        x['neto']=10000*(x.resultado*x.cuota-1)
        if len(x):
            byd=x.groupby('fecha_us').neto.sum(); bd=byd.idxmax(); y=x[x.fecha_us!=bd]
            precio.append(dict(modelo=m,filtro=filtro,n=len(x),aciertos=int(x.resultado.sum()),tasa=round(x.resultado.mean(),4),p_media=round(x[m].mean(),4),equilibrio_medio=round(x.equilibrio.mean(),4),
                simulado_clp=10000*len(x),neto_clp=int(round(x.neto.sum())),rendimiento=round(x.neto.sum()/(10000*len(x)),4),mejor_fecha=bd,n_sin_mejor=len(y),neto_sin_mejor_clp=int(round(y.neto.sum())),
                rendimiento_sin_mejor=round(y.neto.sum()/(10000*len(y)),4) if len(y) else None,fechas_positivas=int((byd>0).sum()),fechas_con_casos=len(byd)))
            for f,z in x.groupby('fecha_us'): porfecha.append(dict(modelo=m,filtro=filtro,fecha=f,n=len(z),neto_clp=int(round(z.neto.sum()))))
            x.assign(modelo=m,filtro=filtro).to_csv(f"salidas/casos_precio_{m}_{'todos' if filtro.startswith('sin filtro') else 'sin_alarmas'}.csv",index=False)
        else: precio.append(dict(modelo=m,filtro=filtro,n=0))
pd.DataFrame(precio).to_csv('salidas/regla_precio_resumen.csv',index=False); pd.DataFrame(porfecha).to_csv('salidas/regla_precio_por_dia.csv',index=False)
res['regla_precio']=precio
json.dump(res,open('salidas/resumen.json','w'),indent=1,ensure_ascii=False,default=str)
print(json.dumps(res,indent=1,ensure_ascii=False,default=str))

# ================= v1.1 (control 19:40): diferencias explícitas y prueba secundaria sin umbral =================
rng2=np.random.default_rng(20261220)
dd_rows=[]
for t in ['todos','hito','ou']:
    x=P if t=='todos' else P[P.tipo==t]; g=x.groupby('gid')
    per={m:g.apply(lambda z: np.mean((z[m]-z.resultado)**2),include_groups=False) for m in MODELS}
    for a,b in [('M1','M0'),('M2','M0'),('M3','M0'),('M3','M2')]:
        dd=(per[a]-per[b]).values; bs=np.array([dd[rng2.integers(0,len(dd),len(dd))].mean() for _ in range(2000)])
        dd_rows.append(dict(tipo=t,comparacion=f'{a}-{b}',dif_observada_por_linea=round(br(x[a],x.resultado)-br(x[b],x.resultado),6),
            dif_observada_media_por_partido=round(dd.mean(),6),media_bootstrap=round(bs.mean(),6),ic95_bajo=round(np.percentile(bs,2.5),6),ic95_alto=round(np.percentile(bs,97.5),6)))
pd.DataFrame(dd_rows).to_csv('salidas/diferencias_brier_detalle.csv',index=False)
# prueba secundaria: sin umbral, 1 línea por partido y método (mayor p - 1/cuota), mismas líneas sin alarmas reproducibles, ambos lados
base=Ptest[~Ptest.alarma_reproducible].copy(); sec=[]; secd=[]
for m in MODELS:
    x=base.copy(); x['dif']=x[m]-x.equilibrio
    x=x.sort_values(['dif','cuota'],ascending=[False,True]).drop_duplicates('gid'); x['neto']=10000*(x.resultado*x.cuota-1)
    byd=x.groupby('fecha_us').neto.sum(); bd=byd.idxmax(); y=x[x.fecha_us!=bd]
    sec.append(dict(modelo=m,n=len(x),partidos=x.gid.nunique(),dif_media=round(x.dif.mean(),4),cuota_media=round(x.cuota.mean(),3),equilibrio_medio=round(x.equilibrio.mean(),4),
        aciertos=int(x.resultado.sum()),tasa=round(x.resultado.mean(),4),simulado_clp=10000*len(x),neto_clp=int(round(x.neto.sum())),rendimiento=round(x.neto.sum()/(10000*len(x)),4),
        mejor_fecha=bd,neto_sin_mejor_clp=int(round(y.neto.sum())),rendimiento_sin_mejor=round(y.neto.sum()/(10000*len(y)),4),dias_positivos=int((byd>0).sum()),dias=len(byd),
        lados={f'{a}|{b}':int(v) for (a,b),v in x.groupby(['tipo','lado']).size().items()}))
    x.assign(modelo=m).to_csv(f'salidas/secundaria_sin_umbral_{m}.csv',index=False)
    for f,z in x.groupby('fecha_us'): secd.append(dict(modelo=m,fecha=f,n=len(z),neto_clp=int(round(z.neto.sum()))))
pd.DataFrame(sec).to_csv('salidas/secundaria_sin_umbral_resumen.csv',index=False); pd.DataFrame(secd).to_csv('salidas/secundaria_sin_umbral_por_dia.csv',index=False)
# controles de código
ou=Ptest[Ptest.tipo=='ou']; kk=['gid','jugador','mercado','linea']; sides=ou.groupby(kk).lado.nunique()
ctrl2=dict(busqueda_precio_lados={f'{a}|{b}':int(v) for (a,b),v in Ptest.groupby(['tipo','lado']).size().items()},
    ou_eventos_prueba=int(len(sides)),ou_con_ambos_lados=int((sides==2).sum()),
    ou_suma_ajustados_min=float(ou.pivot_table(index=kk,columns='lado',values='mercado_aj',aggfunc='first').dropna().sum(axis=1).min()),
    ou_suma_ajustados_max=float(ou.pivot_table(index=kk,columns='lado',values='mercado_aj',aggfunc='first').dropna().sum(axis=1).max()),
    menos_usa_p_complementaria=bool(np.allclose(Ptest[Ptest.lado=='Menos'].M0.values,1-pm.loc[Ptest[Ptest.lado=='Menos'].evento,'M0'].values)),
    hitos_equivalentes_en_busqueda=int(((Ptest.tipo=='hito')&Ptest.evento.isin(mas[mas.tipo=='ou'].evento)).sum()),
    nota='Hito N+ y Más (N-0,5): para el error se conserva solo el O/U; en la búsqueda de precio se mantienen ambas filas, cada una con su propia cuota y la misma p del evento.')
json.dump(dict(controles_codigo=ctrl2,diferencias=dd_rows,secundaria=sec),open('salidas/control_1940.json','w'),indent=1,ensure_ascii=False,default=str)
print(json.dumps(ctrl2,indent=1,ensure_ascii=False,default=str)); print(pd.DataFrame(dd_rows).to_string(index=False)); print(pd.DataFrame(sec).drop(columns=['lados']).to_string(index=False)); print({s['modelo']:s['lados'] for s in sec})
