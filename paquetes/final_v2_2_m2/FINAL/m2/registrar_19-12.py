import sys, json, datetime as dt, pandas as pd, hashlib
sys.path.insert(0,'m2_nba'); import m2, registro
A=pd.read_csv('datos/entrenamiento_m2_2026-11-30_a_2026-12-18.csv')
mod=m2.ajustar(A,'2026-12-19'); json.dump(mod,open('salidas/modelo_m2_corte_2026-12-19.json','w'),indent=1)
L=m2.lineas_de_captura('/home/claude/betano-cuotas/data/ultimo_nba.json'); P=m2.predecir(mod,L)
prot=open('PROTOCOLO_M2_CONGELADO.sha256').read().strip()
filas=[]
for i,r in enumerate(P.itertuples()):
    filas.append(dict(id=f"M2-20261219-{hashlib.sha256(f'{r.partido}|{r.jugador}|{r.mercado}|{r.tipo}|{r.lado}|{r.linea}|{r.corte}'.encode()).hexdigest()[:12]}",
        version=m2.VERSION,protocolo_sha256=prot,modelo_fecha_corte=mod['fecha_corte'],fuente=r.fuente,sha256_fuente=r.sha256_fuente,corte=r.corte,inicio=r.inicio,
        partido=r.partido,jugador=r.jugador,mercado=r.mercado,tipo=r.tipo,lado=r.lado,linea=r.linea,cuota=r.cuota,equilibrio=round(1/r.cuota,6),
        mercado_aj_lado=round(r.mercado_aj_lado,6),p_m2=round(r.p_m2,6),dif_m2=round(r.dif_m2,6)))
ac,rech=registro.agregar('registro/predicciones_m2.csv',filas)
print('modelo',mod['tipos'],'| aceptadas',ac,'rechazadas',len(rech)); 
import collections; print(collections.Counter(x[1] for x in rech)); print(registro.verificar('registro/predicciones_m2.csv'))
print(P.groupby('partido').size().to_dict())
