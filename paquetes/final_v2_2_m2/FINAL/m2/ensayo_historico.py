"""Ensayo del evaluador sobre la reconstrucción histórica (08/12–18/12, walk-forward). NO es la evaluación prospectiva del protocolo."""
import sys, json, pandas as pd, numpy as np
sys.path.insert(0,'m2_nba'); import m2, evaluar
A=pd.read_csv('datos/entrenamiento_m2_2026-11-30_a_2026-12-18.csv'); V,_=m2.preparar(A)
fechas=sorted(V.fecha_us.unique())[7:]; partes=[]
for d in fechas:
    md=m2.ajustar(A,d); x=V[V.fecha_us==d].copy(); x['partido']=x.gid
    x=x.drop_duplicates(subset=['partido','jugador','mercado','tipo','lado','linea'])
    P=m2.predecir(md,x[['partido','jugador','mercado','tipo','lado','linea','cuota','mercado_aj']])
    P['resultado']=x.resultado.values; P['fecha']=d; P['gid']=P.partido; P['p_m1']=np.nan
    # 35/65 en el lado Más del evento (para Brier un lado)
    m1=0.35*x.sim_base.values+0.65*x.mercado_aj.values; P.loc[:, 'p_m1']=np.where(P.lado=='Menos',np.nan,m1)
    partes.append(P)
T=pd.concat(partes); r=evaluar.evaluar(T); json.dump(r,open('salidas/ensayo_historico_evaluador.json','w'),indent=1,default=str); print(json.dumps(r,indent=1,default=str))
