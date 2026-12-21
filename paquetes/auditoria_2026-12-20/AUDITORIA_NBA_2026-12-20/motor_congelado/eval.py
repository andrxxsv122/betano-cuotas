import pandas as pd,numpy as np,sys; pd.set_option('display.width',250)
T=pd.read_csv(f'bt/bt_{sys.argv[1]}.csv'); T=T[T.y.notna()&T.p_sim.notna()].copy()
T['final']=0.35*T.p_sim+0.65*T.m_aj; T['equil']=1/T.cuota; T['roi']=T.y*T.cuota-1
T['grupo']=np.where(T.tipo=='hito','hito Más',T.tipo+' '+T.lado)
br=lambda p,y: ((p-y)**2).mean()
print('n',len(T),'partidos',T.partido.nunique(),'fechas',T.fecha.nunique())
for g,x in T.groupby('grupo'):
    print(f"{g:10s} n={len(x):6d} real={x.y.mean():.3f} mkt={x.m_aj.mean():.3f} sim={x.p_sim.mean():.3f} | Brier mkt={br(x.m_aj,x.y):.4f} sim={br(x.p_sim,x.y):.4f} 35/65={br(x.final,x.y):.4f} | ROI medio={x.roi.mean():+.3f}")
one=T[T.grupo!='ou Menos']
print('UN LADO por evento: Brier mkt',round(br(one.m_aj,one.y),4),'sim',round(br(one.p_sim,one.y),4),'mezcla',round(br(one.final,one.y),4))
# bootstrap por partido de diferencia brier mezcla - mkt
g=one.groupby('partido'); d=g.apply(lambda z: br(z.final,z.y)-br(z.m_aj,z.y),include_groups=False).values
rng=np.random.default_rng(20261219); bs=[d[rng.integers(0,len(d),len(d))].mean() for _ in range(2000)]
print('dif Brier mezcla-mkt por partido: media',round(d.mean(),5),'IC95',np.round(np.percentile(bs,[2.5,97.5]),5))
d2=g.apply(lambda z: br(z.p_sim,z.y)-br(z.m_aj,z.y),include_groups=False).values; bs=[d2[rng.integers(0,len(d2),len(d2))].mean() for _ in range(2000)]
print('dif Brier sim-mkt: media',round(d2.mean(),5),'IC95',np.round(np.percentile(bs,[2.5,97.5]),5))
print('\n== calibración sim por tramo (todas las filas) ==')
T['b']=pd.cut(T.p_sim,[0,.1,.2,.3,.4,.5,.6,.7,.8,.9,.95,1.0001])
print(T.groupby(['b'],observed=True).agg(n=('y','size'),sim=('p_sim','mean'),mkt=('m_aj','mean'),real=('y','mean')).round(3))
print('\n== alta probabilidad (final) vs dinero ==')
T['bf']=pd.cut(T.final,[0,.5,.6,.7,.8,.9,1.0001])
print(T.groupby('bf',observed=True).agg(n=('y','size'),final=('final','mean'),real=('y','mean'),cuota_media=('cuota','mean'),roi=('roi','mean')).round(3))
print('\n== regla valor: final - 1/c >= umbral ==')
for u in [0,0.03,0.06,0.08,0.10]:
    x=T[T.final-T.equil>=u]; byd=x.groupby('fecha').roi.sum()
    print(f"umbral {u:.2f}: n={len(x)} acierto={x.y.mean():.3f} prob_media={x.final.mean():.3f} equil_medio={x.equil.mean():.3f} ROI={x.roi.mean():+.3f} neto_u={x.roi.sum():+.1f} sin_mejor_dia={x.roi.sum()-byd.max():+.1f} dias+={int((byd>0).sum())}/{len(byd)}")
    print('   por grupo:',x.groupby('grupo').roi.agg(['size','mean']).round(3).to_dict('index'))
print('\n== sim pura sim - 1/c >= 0.10 ==')
x=T[T.p_sim-T.equil>=0.10]; print(len(x),x.y.mean().round(3),x.roi.mean().round(3),x.groupby('grupo').roi.agg(['size','mean']).round(3).to_dict('index'))
print('\n== ROI por grupo y tramo de cuota (todas) ==')
T['bc']=pd.cut(T.cuota,[1,1.25,1.4,1.6,2.0,3,100])
print(T.pivot_table(index='grupo',columns='bc',values='roi',aggfunc='mean',observed=True).round(3))
print(T.pivot_table(index='grupo',columns='bc',values='roi',aggfunc='size',observed=True))
