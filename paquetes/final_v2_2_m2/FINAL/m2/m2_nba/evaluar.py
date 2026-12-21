"""Evaluación de M2 según el protocolo congelado. Entradas: tabla con p_m2, mercado_aj_lado, cuota, lado, tipo, evento/gid, fecha y resultado
(los resultados se unen aquí, nunca en el registro). Opcional: columna p_m1 (35/65) solo donde exista simulación del mismo corte."""
import numpy as np, pandas as pd
def _br(p,y): return float(np.mean((np.asarray(p)-np.asarray(y))**2))
def _boot(per_game_diff, seed=20261219, B=2000):
    rng=np.random.default_rng(seed); d=np.asarray(per_game_diff)
    bs=np.array([d[rng.integers(0,len(d),len(d))].mean() for _ in range(B)]); return float(bs.mean()),float(np.percentile(bs,2.5)),float(np.percentile(bs,97.5))
def evaluar(T):
    T=T[T.resultado.notna()].copy(); T['resultado']=T.resultado.astype(int); out={}
    one=T[(T.tipo_ref==T.tipo)&((T.tipo=='hito')|(T.lado=='Más'))]          # un lado por evento
    out['n_un_lado']=len(one); out['partidos']=int(one.gid.nunique()); out['fechas']=sorted(one.fecha.unique().tolist())
    comps=[('p_m2','mercado_aj_lado')]+([('p_m2','p_m1')] if 'p_m1' in one and one.p_m1.notna().any() else [])
    out['brier']={}
    for a,b in comps:
        x=one.dropna(subset=[a,b]); g=x.groupby('gid')
        per=g.apply(lambda z: np.mean((z[a]-z.resultado)**2)-np.mean((z[b]-z.resultado)**2),include_groups=False)
        mb,lo,hi=_boot(per.values)
        out['brier'][f'{a}-{b}']=dict(n=len(x),brier_a=_br(x[a],x.resultado),brier_b=_br(x[b],x.resultado),dif_por_linea=_br(x[a],x.resultado)-_br(x[b],x.resultado),
                                      media_por_partido=float(per.mean()),media_bootstrap=mb,ic95=[lo,hi])
    ou=one[one.tipo=='ou']
    if len(ou):
        per=ou.groupby('gid').apply(lambda z: (z.resultado-z.mercado_aj_lado).mean(),include_groups=False); mb,lo,hi=_boot(per.values)
        per2=ou.groupby('gid').apply(lambda z: (z.resultado-z.p_m2).mean(),include_groups=False); mb2,lo2,hi2=_boot(per2.values)
        out['sesgo_mas_ou']=dict(n=len(ou),tasa_real=float(ou.resultado.mean()),mercado_medio=float(ou.mercado_aj_lado.mean()),m2_medio=float(ou.p_m2.mean()),
            real_menos_mercado_ic95=[lo,hi],real_menos_m2_ic95=[lo2,hi2])
    x=T.copy(); x['dif']=x.p_m2-1/x.cuota
    x=x.sort_values(['dif','cuota'],ascending=[False,True]).drop_duplicates('gid'); x['neto']=10000*(x.resultado*x.cuota-1)
    byd=x.groupby('fecha').neto.sum(); bd=byd.idxmax(); y=x[x.fecha!=bd]
    out['regla_secundaria']=dict(n=len(x),neto_clp=int(round(x.neto.sum())),rendimiento=float(x.neto.sum()/(10000*len(x))),mejor_fecha=bd,
        neto_sin_mejor_clp=int(round(y.neto.sum())),dias_positivos=int((byd>0).sum()),dias=int(len(byd)))
    return out
