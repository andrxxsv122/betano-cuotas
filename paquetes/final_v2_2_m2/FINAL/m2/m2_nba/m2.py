"""M2 · NBA experimental (paralelo al control 2.2; NO es modelo de producción).
Logística L2 (C=1) sobre logit(mercado ajustado), ajustada por separado para hitos y O/U, con el diseño del walk-forward v1.1:
filas válidas (jugó, con resultado, sin NO ESTIMABLE), evento por umbral entero del lado Más, hito N+ == Más (N-0,5)
(se conserva el O/U para ajustar), un solo lado (Más) para ajustar y medir error, y Menos = 1 - p(Más) al predecir.
Solo usa fechas estrictamente anteriores a la fecha de corte."""
import re, json, hashlib, math, os, csv, datetime as dt
import numpy as np, pandas as pd
from sklearn.linear_model import LogisticRegression
VERSION='M2-exp-1.0'; C_REG=1.0
MAP={'Total Points':'pts','Total Rebounds':'reb','Total Assists':'ast','Total Three Point Shots Scored':'triples',
'Total Points, Rebounds and Assists':'pra','Total Rebounds and Assists':'ra','Total Points and Rebounds':'pr',
'Total Points and Assists':'pa','Total Steals':'rob','Total Blocks':'tap','Total Turnovers':'perd','Total Steals and Blocks':'sb'}
def logit(p): p=np.clip(np.asarray(p,float),1e-4,1-1e-4); return np.log(p/(1-p))
def umbral_mas(tipo,linea): return int(linea) if tipo=='hito' else int(math.floor(linea))+1
# ---------- mercado ajustado (igual que v1.3 / auditoría) ----------
def mercado_ajustado(df):
    """df con jugador, mercado, tipo, lado, linea, cuota (y partido). O/U: normaliza ambos lados; hitos: 1/c dividido por 1,08/1,10/1,15."""
    df=df.copy(); imp=1/df.cuota; out=np.empty(len(df))
    key=['partido','jugador','mercado','linea']
    ou=df[df.tipo=='ou']; tot=ou.assign(i=1/ou.cuota).groupby(key).i.transform('sum'); nlados=ou.groupby(key).lado.transform('nunique')
    for i,(idx,r) in enumerate(df.iterrows()):
        c=r.cuota
        if r.tipo=='hito': out[i]=min((1/c)/(1.08 if c<=1.40 else (1.10 if c<=1.60 else 1.15)),0.99)
        else: out[i]=(1/c)/tot.loc[idx] if nlados.loc[idx]==2 else (1/c)/1.06
    df['mercado_aj']=out; return df
# ---------- entrenamiento ----------
def preparar(A):
    A=A[(A.jugo==True)&A.resultado.notna()&~(A.noest_ceros.astype(bool)|A.noest_ceros_rol.astype(bool))].copy()
    A['resultado']=A.resultado.astype(int); A['gid']=A.juego+'|'+A.fecha_us
    A['evento']=[f"{g}|{j}|{m}|{umbral_mas(t,l)}" for g,j,m,t,l in zip(A.gid,A.jugador,A.mercado,A.tipo,A.linea)]
    mas=A[(A.tipo=='hito')|(A.lado=='Más')].copy(); mas['prio']=np.where(mas.tipo=='ou',0,1)
    mas=mas.sort_values('prio').drop_duplicates('evento',keep='first')
    return A, mas
def ajustar(A, fecha_corte):
    """Ajusta con fechas < fecha_corte. Devuelve dict serializable."""
    _,mas=preparar(A); tr=mas[mas.fecha_us<fecha_corte]
    if len(tr)==0 or (tr.fecha_us>=fecha_corte).any(): raise ValueError('ventana de entrenamiento inválida')
    mod={'version':VERSION,'C':C_REG,'fecha_corte':fecha_corte,'fechas':sorted(tr.fecha_us.unique().tolist()),'tipos':{}}
    for t in ['hito','ou']:
        x=tr[tr.tipo==t]; lr=LogisticRegression(C=C_REG,max_iter=1000).fit(logit(x.mercado_aj).reshape(-1,1),x.resultado.values)
        mod['tipos'][t]={'intercepto':float(lr.intercept_[0]),'coef':float(lr.coef_[0][0]),'n':int(len(x))}
    mod['hash_datos']=hashlib.sha256(pd.util.hash_pandas_object(tr[['evento','mercado_aj','resultado']],index=False).values.tobytes()).hexdigest()
    return mod
def p_mas(mod, tipo, mercado_aj_mas):
    c=mod['tipos'][tipo]; z=c['intercepto']+c['coef']*logit(mercado_aj_mas); return 1/(1+np.exp(-z))
def predecir(mod, L):
    """L: líneas de un corte con partido, jugador, mercado, tipo, lado, linea, cuota, mercado_aj. Devuelve p_m2 por fila (Menos = 1-p(Más))."""
    L=L.copy(); L['umbral_mas']=[umbral_mas(t,l) for t,l in zip(L.tipo,L.linea)]
    L['evento']=L.partido+'|'+L.jugador+'|'+L.mercado+'|'+L.umbral_mas.astype(str)
    # mercado del lado Más del evento: O/U Más si existe; si no, el hito
    mas=L[(L.tipo=='hito')|(L.lado=='Más')].copy(); mas['prio']=np.where(mas.tipo=='ou',0,1)
    ref=mas.sort_values('prio').drop_duplicates('evento').set_index('evento')
    pm=pd.Series([p_mas(mod,t,m) for t,m in zip(ref.tipo,ref.mercado_aj)],index=ref.index)
    L['tipo_ref']=ref.tipo.reindex(L.evento).values
    v=pm.reindex(L.evento).values; L['p_m2']=np.where(L.lado=='Menos',1-v,v)
    L['mercado_aj_lado']=np.where(L.lado=='Menos',1-ref.mercado_aj.reindex(L.evento).values,ref.mercado_aj.reindex(L.evento).values)
    L['dif_m2']=L.p_m2-1/L.cuota
    return L
# ---------- lectura de un corte Betano ----------
def lineas_de_captura(ruta_json):
    d=json.load(open(ruta_json)); gen=d['generado']; rows=[]
    for p in d['partidos']:
        if '(' in p['name']: continue   # virtuales
        for m in p['markets']:
            base=re.sub(r'\s*\[.*\]$','',m['name']).strip(); st=MAP.get(base)
            if not st: continue
            for s in m['selections']:
                if not s.get('player'): continue
                mt=re.match(r'^(\d+)\+$',s['name']); mo=re.match(r'^(Over|Under) ([\d.]+)$',s['name'])
                if mt: rows.append(dict(partido=p['name'],inicio=p['startTime'],jugador=s['player'],mercado=st,tipo='hito',lado='Más',linea=float(mt.group(1)),cuota=s['price']))
                elif mo: rows.append(dict(partido=p['name'],inicio=p['startTime'],jugador=s['player'],mercado=st,tipo='ou',lado='Más' if mo.group(1)=='Over' else 'Menos',linea=float(mo.group(2)),cuota=s['price']))
    L=pd.DataFrame(rows).drop_duplicates(subset=['partido','jugador','mercado','tipo','lado','linea'])
    L['corte']=gen; L['fuente']=os.path.abspath(ruta_json); L['sha256_fuente']=hashlib.sha256(open(ruta_json,'rb').read()).hexdigest()
    return mercado_ajustado(L)
