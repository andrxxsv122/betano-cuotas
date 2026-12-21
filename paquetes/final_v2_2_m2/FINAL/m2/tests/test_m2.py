"""Pruebas de M2: fuga temporal, reproducción del walk-forward v1.1, registro inmutable y equivalencias. Ejecutar: python3 tests/test_m2.py"""
import sys, os, json, tempfile, datetime as dt, numpy as np, pandas as pd
BASE=os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0,os.path.join(BASE,'m2_nba'))
import m2, registro, evaluar
A=pd.read_csv(os.path.join(BASE,'datos/entrenamiento_m2_2026-11-30_a_2026-12-18.csv'))
res=[]
def ok(nombre,cond): res.append((nombre,bool(cond))); print(('OK    ' if cond else 'FALLA ')+nombre)
# 1. fuga: el modelo con corte d solo contiene fechas < d
mod=m2.ajustar(A,'2026-12-10'); ok('1. entrenamiento solo con fechas < corte',max(mod['fechas'])<'2026-12-10')
# 2. cambiar resultados de días >= corte no cambia el modelo
B=A.copy(); B.loc[B.fecha_us>='2026-12-10','resultado']=1-B.loc[B.fecha_us>='2026-12-10','resultado']
mod2=m2.ajustar(B,'2026-12-10'); ok('2. resultados futuros alterados no cambian coeficientes',mod==mod2)
# 3. reproducción exacta de las predicciones M2 del walk-forward v1.1
v11=pd.read_csv(os.path.join(BASE,'datos/walkforward_v1_1_predicciones.csv')); _,mas=m2.preparar(A); err=0
for d in sorted(v11.fecha_us.unique()):
    md=m2.ajustar(A,d); x=mas[mas.fecha_us==d]; p=np.array([m2.p_mas(md,t,m) for t,m in zip(x.tipo,x.mercado_aj)])
    ref=v11[v11.fecha_us==d].set_index('evento').M2.reindex(x.evento).values; err=max(err,np.nanmax(np.abs(p-ref)))
ok(f'3. reproduce M2 de walk-forward v1.1 (máx. diferencia {err:.2e})',err<1e-9)
# 4. Menos = 1 - Más y cuotas propias; hito equivalente conserva su cuota
L=pd.DataFrame([dict(partido='X',jugador='J',mercado='pts',tipo='ou',lado='Más',linea=9.5,cuota=1.9),dict(partido='X',jugador='J',mercado='pts',tipo='ou',lado='Menos',linea=9.5,cuota=1.9),
                dict(partido='X',jugador='J',mercado='pts',tipo='hito',lado='Más',linea=10,cuota=1.85)])
P=m2.predecir(mod,m2.mercado_ajustado(L))
ok('4. Menos = 1 - p(Más)',abs(P.p_m2.iloc[0]+P.p_m2.iloc[1]-1)<1e-12)
ok('5. hito 10+ usa la p del evento O/U 9.5 y conserva su cuota',abs(P.p_m2.iloc[2]-P.p_m2.iloc[0])<1e-12 and P.cuota.iloc[2]==1.85)
# 6-9. registro
with tempfile.TemporaryDirectory() as td:
    ruta=os.path.join(td,'r.csv'); base=dict(id='a',corte='2026-12-20T18:00:00-03:00',inicio='2026-12-20T21:00:00-03:00',p_m2=0.5,cuota=2)
    t0=dt.datetime(2026,12,20,20,0,tzinfo=dt.timezone(dt.timedelta(hours=-3)))
    ac,_=registro.agregar(ruta,[base],ahora_utc=t0); ok('6. acepta predicción previa al inicio',ac==1)
    ac,r=registro.agregar(ruta,[dict(base,id='b')],ahora_utc=dt.datetime(2026,12,21,1,0,tzinfo=dt.timezone.utc)); ok('7. rechaza registro después del inicio',ac==0 and r[0][1].startswith('registrada'))
    ac,r=registro.agregar(ruta,[dict(base,id='c',corte='2026-12-20T22:00:00-03:00')],ahora_utc=t0); ok('8. rechaza corte posterior al inicio',ac==0)
    ac,r=registro.agregar(ruta,[base],ahora_utc=t0); ok('9. rechaza ID repetido',ac==0)
    try: registro.agregar(ruta,[dict(base,id='d',resultado=1)],ahora_utc=t0); ok('10. rechaza columnas de resultado',False)
    except ValueError: ok('10. rechaza columnas de resultado',True)
    txt=open(ruta).read().replace(',0.5,',',0.9,'); open(ruta,'w').write(txt); ok('11. detecta alteración de una fila',registro.verificar(ruta)[0] is False)
# 12. registro real del 19/12 íntegro y sin resultados
rr=os.path.join(BASE,'registro/predicciones_m2.csv'); v=registro.verificar(rr); R=pd.read_csv(rr)
ok(f'12. registro 19/12 íntegro ({len(R)} filas) y sin columnas de resultado',v[0] and not ({'resultado','jugo'}&set(R.columns)))
ok('13. todas las filas del 19/12 con corte < inicio y registradas antes del inicio',all(pd.to_datetime(R.corte,utc=True)<pd.to_datetime(R.inicio,utc=True)) and all(pd.to_datetime(R.registrado_utc,utc=True)<pd.to_datetime(R.inicio,utc=True)))
print(f'{sum(c for _,c in res)}/{len(res)} pruebas OK'); sys.exit(0 if all(c for _,c in res) else 1)
