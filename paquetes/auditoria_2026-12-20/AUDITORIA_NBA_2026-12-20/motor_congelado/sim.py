import json,re,unicodedata,math,hashlib,sys,collections
import numpy as np,pandas as pd
sys.path.insert(0,'/home/claude/w/src'); from atl1219 import rows as ATL
VER='NBA-v1.3-rep-20261220'; SEED=20261220; N=20000
def nm(s): s=unicodedata.normalize('NFKD',str(s)).encode('ascii','ignore').decode().lower(); s=re.sub(r'[^a-z ]','',s.replace('-',' ')); return re.sub(r'\b(jr|sr|ii|iii|iv)\b','',s).split().__str__()
B=pd.read_csv('/home/claude/w/jugadores_partidos.csv')
for j,p,r,a,t,s,b,to in ATL: B.loc[len(B)]=dict(fecha='2026-12-19',partido_id=0,equipo='ATL',rival='ORL',local=1,jugador_id=-1,jugador=j,titular=np.nan,no_jugo=0,min=np.nan,pts=p,reb=r,ast=a,triples=t,rob=s,tap=b,perd=to,pra=p+r+a)
B['k']=B.jugador.map(nm); B=B.sort_values('fecha')
B['ra']=B.reb+B.ast; B['pr']=B.pts+B.reb; B['pa']=B.pts+B.ast; B['sb']=B.rob+B.tap
TEAM={'Cleveland Cavaliers':'CLE','Utah Jazz':'UTAH','Miami Heat':'MIA','Sacramento Kings':'SAC','New Orleans Pelicans':'NO','San Antonio Spurs':'SA','Atlanta Hawks':'ATL','Oklahoma City Thunder':'OKC','Milwaukee Bucks':'MIL','Golden State Warriors':'GS','Boston Celtics':'BOS','Detroit Pistons':'DET','Los Angeles Clippers':'LAC','Indiana Pacers':'IND'}
MAP={'Total Points':'pts','Total Rebounds':'reb','Total Assists':'ast','Total Three Point Shots Scored':'triples','Total Points, Rebounds and Assists':'pra','Total Rebounds and Assists':'ra','Total Points and Rebounds':'pr','Total Points and Assists':'pa','Total Steals':'rob','Total Blocks':'tap','Total Turnovers':'perd','Total Steals and Blocks':'sb'}
COMP={'pra':['pts','reb','ast'],'ra':['reb','ast'],'pr':['pts','reb'],'pa':['pts','ast'],'sb':['rob','tap']}
# estados ESPN (copia 20/12 14:33 CL); OUT y dudosos
OUT=set(map(nm,["Nae'Qwan Tomlin","Darryn Peterson","Josh Green","Keegan Murray","Ben Simmons","Bennedict Mathurin","Karlo Matkovic","Tobias Harris","Jayden Quaintance","De'Aaron Fox","Keldon Johnson","Aaron Wiggins","Mouhamed Gueye","CJ McCollum","Jalen Johnson","Asa Newell","Henri Veesaar","Alex Caruso","Ajay Mitchell","Jalen Williams","Thomas Sorber","Cason Wallace","Chet Holmgren","Jaime Jaquez Jr.","Myles Turner","Moses Moody","Jimmy Butler III","Kristaps Porzingis","Javonte Green","Paul Reed","Cade Cunningham","Taurean Prince","Yanic Konan Niederhauser","Aaron Gordon","Bradley Beal","Jordan Miller","Johnny Furphy","Tyrese Haliburton","Quenton Jackson","Ben Sheppard"]))
DUDA={nm(x):e for x,e in [("Andrew Wiggins","Q"),("Davion Mitchell","P"),("Bryce McGowens","P"),("Trendon Watford","Q"),("AJ Johnson","DTD"),("Jaylin Williams","Q"),("Nate Ament","Q"),("Caris LeVert","Q"),("Gui Santos","Q"),("De'Anthony Melton","Q"),("Draymond Green","Q"),("Stephen Curry","Q"),("Neemias Queta","Q"),("Jalen Duren","Q"),("Isaiah Jackson","Q"),("Brandon Ingram","Q"),("Braden Smith","Q")]}
# partidos del equipo -> puntos totales recientes
G=B.dropna(subset=['pts']).groupby(['fecha','equipo','rival']).pts.sum().reset_index()
def tot_prom(eq):
    g=G[G.equipo==eq].sort_values('fecha').tail(10); r=[G[(G.fecha==f)&(G.equipo==o)].pts.sum() for f,o in zip(g.fecha,g.rival)]
    return float(np.mean(g.pts.values+np.array(r)))
def ultimas(eq,n=2): return sorted(G[G.equipo==eq].fecha.unique())[-n:]
caps=[json.load(open(f'/home/claude/w/lote{i}.json')) for i in (1,2)]
filas=[]
for cap in caps:
  for p in cap['partidos']:
    h,a=p['name'].split(' - '); eh,ea=TEAM[h],TEAM[a]
    for m in p['markets']:
      base=re.sub(r'\s*\[.*\]$','',m['name']).strip()
      for s in m['selections']:
        filas.append(dict(corte=cap['generado'],partido=p['name'],inicio=p['startTime'],eh=eh,ea=ea,mercado_raw=m['name'],base=base,sel=s['name'],line=s.get('line'),cuota=s['price'],jugador=(s.get('player') or None),sid=s['selectionId']))
I=pd.DataFrame(filas)
I['uid']=I.partido+'|'+I.mercado_raw+'|'+I.jugador.fillna('')+'|'+I.sel
dup=I.duplicated('uid').sum(); I=I.drop_duplicates('uid').reset_index(drop=True)
def fam(r):
    b=r.base
    if pd.notna(r.jugador) and b in MAP and (re.match(r'^\d+\+$',str(r.sel)) or re.match(r'^(Over|Under) ',str(r.sel))): return 'prop_modelable'
    if pd.notna(r.jugador): return 'prop_jugador_otro'
    if b in('Winner','Handicap','Total Points','End of Regulation Result'): return 'principal_equipo'
    if 'H2H' in b: return 'h2h'
    return 'equipo_otro'
I['familia']=I.apply(fam,axis=1)
# --- props modelables ---
P=I[I.familia=='prop_modelable'].copy()
P['stat']=P.base.map(MAP)
P['tipo']=np.where(P.sel.str.endswith('+'),'hito','ou')
P['lado']=np.where(P.sel.str.startswith('Under'),'Menos','Más')
P['linea']=[float(re.findall(r'[\d.]+',s)[0]) for s in P.sel]
P['umbral']=[int(l) if t=='hito' else int(math.floor(l))+1 for t,l in zip(P.tipo,P.linea)]   # Más gana si valor>=umbral
# mercado ajustado
key=['partido','jugador','stat','linea','tipo']
ou=P[P.tipo=='ou']; tot=(1/ou.cuota).groupby([ou[k] for k in key]).transform('sum'); nl=ou.groupby(key).lado.transform('nunique')
P['m_aj']=np.nan
P.loc[ou.index,'m_aj']=np.where(nl==2,(1/ou.cuota)/tot,(1/ou.cuota)/1.06)
hi=P.tipo=='hito'; c=P.loc[hi,'cuota']; P.loc[hi,'m_aj']=np.minimum((1/c)/np.where(c<=1.40,1.08,np.where(c<=1.60,1.10,1.15)),0.99)
# equipo del jugador
P['k']=P.jugador.map(nm)
last_team=B.dropna(subset=['min']).groupby('k').equipo.last()
P['equipo']=P.k.map(last_team)
# --- simulación por partido ---
rng=np.random.default_rng(SEED)
# líneas principales del resumen Betano 18:41 (spread del local, total)
MAIN={'Cleveland Cavaliers - Utah Jazz':(-8.5,237.5),'Miami Heat - Sacramento Kings':(-14.5,233.5),'New Orleans Pelicans - San Antonio Spurs':(10.5,225.5),'Atlanta Hawks - Oklahoma City Thunder':(1.5,228.5),'Milwaukee Bucks - Golden State Warriors':(3.5,232.5),'Boston Celtics - Detroit Pistons':(-9.5,214.5),'Los Angeles Clippers - Indiana Pacers':(4.5,224.5)}
spreads={k:v[0] for k,v in MAIN.items()}; totals={k:v[1] for k,v in MAIN.items()}
info={}
def perfil(k):
    g=B[(B.k==k)&(B.no_jugo==0)]
    gm=g.dropna(subset=['min']); gm=gm[gm['min']>0]
    if len(gm)<3: return None
    l3=gm['min'].tail(3).mean(); l10=gm['min'].tail(10).mean(); r15=gm.tail(15)
    return dict(min_base=0.5*l3+0.5*l10,l3=l3,l10=l10,r15=r15,n=len(gm),tit=g.titular.tail(5).mean())
res={}
for part,Pp in P.groupby('partido'):
    eh,ea=Pp.eh.iloc[0],Pp.ea.iloc[0]
    sp=spreads.get(part,0.0); tt=totals.get(part)
    pace_base=tt/(0.5*(tot_prom(eh)+tot_prom(ea))) if tt else 1.0
    info[part]=dict(spread=sp,total=tt,pace=pace_base,tot_eh=tot_prom(eh),tot_ea=tot_prom(ea))
    pace=pace_base*rng.uniform(0.94,1.06,N)
    marg=rng.normal(-sp,13.9,N)  # margen local (spread local negativo = favorito)
    fac_ra=rng.normal(1,0.08,N)
    blow=np.clip((np.abs(marg)-15)/15*0.25,0,0.25)
    for k,Pk in Pp.groupby('k'):
        pf=perfil(k)
        if pf is None: continue
        r15=pf['r15']; mins_hist=r15['min'].values
        for shift_name,shift in [('c',0.0),('m',-2.5),('p',2.5)]:
            mins=np.clip(rng.normal(pf['min_base']+shift,3,N),0,48)
            if pf['tit']>=0.5: mins=mins*(1-blow)
            idx=rng.integers(0,len(r15),N)
            for st in Pk.stat.unique():
                comps=COMP.get(st,[st]); val=np.zeros(N)
                for cpt in comps:
                    rate_g=(r15[cpt].values/np.maximum(mins_hist,1)); mean=rate_g.mean()
                    rate=0.5*rate_g[idx]+0.5*mean
                    lam=rate*mins*(pace if cpt in('pts','triples') else (pace*fac_ra if cpt in('reb','ast') else pace))
                    val+=rng.poisson(np.nan_to_num(np.maximum(lam,0)))
                res[(part,k,st,shift_name)]=val
def psim(r,sh):
    v=res.get((r.partido,r.k,r.stat,sh));
    if v is None: return np.nan
    pm=(v>=r.umbral).mean(); return pm if r.lado=='Más' else 1-pm
P['p_sim']=P.apply(lambda r: psim(r,'c'),axis=1)
P['p_sim_cons']=P.apply(lambda r: psim(r,'m' if r.lado=='Más' else 'p'),axis=1)
P['p_mkt']=np.where(P.lado=='Menos',P.m_aj,P.m_aj)  # m_aj ya es del lado de la fila
P['final']=0.35*P.p_sim+0.65*P.m_aj; P['final_cons']=0.35*P.p_sim_cons+0.65*P.m_aj
P['equil']=1/P.cuota; P['ventaja_cons']=P.final_cons-P.equil; P['ventaja']=P.final-P.equil
P['techo']=0.35+0.65*P.m_aj-P.equil   # ventaja si sim=100 %
# frecuencias exactas L10 / L3 y cercanía
def hist(r):
    g=B[(B.k==r.k)&(B.no_jugo==0)].tail(10)
    if r.stat in COMP: v=g[COMP[r.stat]].sum(axis=1,min_count=len(COMP[r.stat])).values
    else: v=g[r.stat].values
    v=v[~np.isnan(v)]
    if len(v)==0: return pd.Series(dict(n10=0,ac10=np.nan,l3='',cerca=np.nan))
    ok=(v>=r.umbral) if r.lado=='Más' else (v<r.umbral)
    cerca=int(np.sum(np.abs(v-r.umbral+ (0 if r.lado=='Más' else 0.0))<=1)) if True else 0
    # cercanía absoluta <=1 al umbral entero (ambos lados)
    cerca=int(np.sum((v>=r.umbral-1)&(v<=r.umbral)))
    return pd.Series(dict(n10=len(v),ac10=int(ok.sum()),l3=','.join(str(int(x)) for x in v[-3:]),cerca=cerca))
P=P.join(P.apply(hist,axis=1))
# alarmas
def alarmas(r):
    crit=[];imp=[];ctx=[]
    if r.k in OUT: crit.append('jugador OUT')
    if r.k in DUDA and DUDA[r.k] in('Q','DTD'): crit.append(f'jugador {DUDA[r.k]}')
    if pd.isna(r.p_sim): crit.append('sin box score/minutos')
    eq=r.equipo
    qs=[n for n,e in DUDA.items() if e in('Q','DTD') and last_team.get(n)==eq and n!=r.k]
    if qs: imp.append('compañero Q: '+'/'.join(x.strip("[]'").replace("', '",' ') for x in qs))
    pf=perfil(r.k)
    if pf and pf['l10']>0 and abs(pf['l3']-pf['l10'])/pf['l10']>0.25: imp.append(f"cambio minutos L3 {pf['l3']:.0f} vs L10 {pf['l10']:.0f}")
    if eq in NUEVAS: imp.append('baja nueva en su equipo: '+NUEVAS[eq])
    if r.cerca>=2: imp.append(f'{int(r.cerca)} casos al ras en 10')
    if eq=='ATL': ctx.append('ATL en B2B; 19/12 sin minutos en base')
    if r.stat in('rob','tap','sb') and r.linea<=1: ctx.append('conteo bajo')
    return pd.Series(dict(al_crit='; '.join(crit),al_imp='; '.join(imp),al_ctx='; '.join(ctx)))
# bajas nuevas: OUT que jugaron >=20 min en alguno de los 2 últimos partidos de su equipo
NUEVAS={}
for k in OUT:
    g=B[(B.k==k)].dropna(subset=['min'])
    if len(g)==0: continue
    eq=g.equipo.iloc[-1]; ff=ultimas(eq,2)
    if ((g.fecha.isin(ff))&(g['min']>=20)).any(): NUEVAS[eq]=(NUEVAS.get(eq,'')+' '+g.jugador.iloc[-1]).strip()
P=P.join(P.apply(alarmas,axis=1))
P['estado']=np.where(P.al_crit!='','pendiente',np.where(P.al_imp!='','filtrada_alarma','filtrada'))
I.to_csv('/home/claude/w/inventario_20261220.csv',index=False)
P.drop(columns=[]).to_csv('/home/claude/w/props_sim_20261220.csv',index=False)
json.dump(dict(version=VER,seed=SEED,N=N,info=info,nuevas=NUEVAS,dup=int(dup),sha=[hashlib.sha256(open(f'/home/claude/w/lote{i}.json','rb').read()).hexdigest() for i in(1,2)]),open('/home/claude/w/meta.json','w'),indent=1,default=float)
print(json.load(open('/home/claude/w/meta.json')))
print(I.groupby(['partido','familia']).size().unstack(fill_value=0))
print(P.estado.value_counts(), P.p_sim.isna().sum(), len(P))
