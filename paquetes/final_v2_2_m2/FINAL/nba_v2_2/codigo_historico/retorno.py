import pandas as pd, numpy as np
A=pd.read_csv('/home/claude/hist/work/auditoria_historica_lineas.csv')
n0=len(A); A=A[A.jugo & A.resultado.notna()].copy(); A['resultado']=A.resultado.astype(int)
low=((A.tipo=='ou')&(A.linea==0.5))|((A.tipo=='hito')&(A.linea==1))
A['co']=A.cerca10>=2; A['ce']=(A.cerca10>=2)&~low; A['eqp']=A.ausentes_proxy.fillna('').str.len()>0
CONF={'A_base':('base','co',False,None),'B_ceros':('ceros','co',True,None),'C_ceros_cerca05':('ceros','ce',True,None),'D_ceros_rol_n3':('ceros_rol','ce',True,3),'E_ceros_rol_n8':('ceros_rol','ce',True,8)}
A['clp']=10000*(A.resultado*A.cuota-1)
rows=[]
for k,(m,ce,ne,eqn) in CONF.items():
    al=A[ce].copy()
    if ne: al|=A[f'noest_{m}']
    if eqn: al|=A['eqp']&(A[f'ncomp_{m}']<eqn)
    est=~A[f'noest_{m}'] if ne else pd.Series(True,index=A.index)
    for lista,mask in [('>=72% sin alarma',(A[f'final_{m}']>=0.72)&est&~al),('+6 cons sin alarma',((A[f'final_adv_{m}']-A.equilibrio)>=0.06)&est&~al)]:
        x=A[mask]; byd=x.groupby('fecha_us').clp.sum(); bd=byd.idxmax()
        y=x[x.fecha_us!=bd]
        rows.append(dict(conf=k,lista=lista,n=len(x),aciertos=int(x.resultado.sum()),tasa=round(x.resultado.mean(),4),equilibrio_medio=round(x.equilibrio.mean(),4),
            apostado_clp=10000*len(x),neto_clp=int(round(x.clp.sum())),roi=round(x.clp.sum()/(10000*len(x)),4),mejor_fecha=bd,neto_mejor_fecha=int(round(byd.max())),
            n_sin_mejor=len(y),neto_sin_mejor_clp=int(round(y.clp.sum())),roi_sin_mejor=round(y.clp.sum()/(10000*len(y)),4) if len(y) else None))
R=pd.DataFrame(rows); R.to_csv('retornos_listas.csv',index=False); print('filas',n0,'con resultado',len(A)); print(R.to_string(index=False))
c=pd.read_csv('/home/claude/hist/work/cortes_elegidos.csv'); c=c[c.box&(c.fecha_us<'2026-12-19')]
print('cortes',len(c),'fechas',c.fecha_us.min(),c.fecha_us.max(),'n fechas',c.fecha_us.nunique(),'min_antes min/mediana/max',c.mins_antes.min(),c.mins_antes.median(),c.mins_antes.max())
print('procesados únicos (juego,fecha):',A.groupby(['juego','fecha_us']).ngroups,'| nombres únicos',A.juego.nunique())
print('excluido:',set(zip(c.name,c.fecha_us))-set(zip(A.juego,A.fecha_us)))
