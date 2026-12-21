"""Walk-forward de la sim v1.3 reimplementada (misma lógica que sim.py) sobre cortes Betano históricos.
Sin lesiones históricas: solo jugadores que jugaron (sesgo de supervivencia declarado)."""
import json,re,math,glob,os,sys,unicodedata
import numpy as np,pandas as pd
N=20000; SEED=20261220
def nm(s): s=unicodedata.normalize('NFKD',str(s)).encode('ascii','ignore').decode().lower(); s=re.sub(r'[^a-z ]','',s.replace('-',' ')); return ' '.join(w for w in s.split() if w not in('jr','sr','ii','iii','iv'))
FULL={'Atlanta Hawks':'ATL','Boston Celtics':'BOS','Brooklyn Nets':'BKN','Charlotte Hornets':'CHA','Chicago Bulls':'CHI','Cleveland Cavaliers':'CLE','Dallas Mavericks':'DAL','Denver Nuggets':'DEN','Detroit Pistons':'DET','Golden State Warriors':'GS','Houston Rockets':'HOU','Indiana Pacers':'IND','Los Angeles Clippers':'LAC','Los Angeles Lakers':'LAL','Memphis Grizzlies':'MEM','Miami Heat':'MIA','Milwaukee Bucks':'MIL','Minnesota Timberwolves':'MIN','New Orleans Pelicans':'NO','New York Knicks':'NY','Oklahoma City Thunder':'OKC','Orlando Magic':'ORL','Philadelphia 76ers':'PHI','Phoenix Suns':'PHX','Portland Trail Blazers':'POR','Sacramento Kings':'SAC','San Antonio Spurs':'SA','Toronto Raptors':'TOR','Utah Jazz':'UTAH','Washington Wizards':'WSH'}
MAP={'Total Points':'pts','Total Rebounds':'reb','Total Assists':'ast','Total Three Point Shots Scored':'triples','Total Points, Rebounds and Assists':'pra','Total Rebounds and Assists':'ra','Total Points and Rebounds':'pr','Total Points and Assists':'pa','Total Steals':'rob','Total Blocks':'tap','Total Turnovers':'perd','Total Steals and Blocks':'sb'}
COMP={'pra':['pts','reb','ast'],'ra':['reb','ast'],'pr':['pts','reb'],'pa':['pts','ast'],'sb':['rob','tap']}
B=pd.read_csv('/home/claude/w/jugadores_partidos.csv'); B['k']=B.jugador.map(nm); B=B.sort_values('fecha')
for c,v in COMP.items(): B[c]=B[v].sum(axis=1,min_count=len(v))
def lineas(p,gen):
    rows=[];sp=tt=None;cands_h=[];cands_t=[]
    h,a=p['name'].split(' - ')
    for m in p['markets']:
        base=re.sub(r'\s*\[.*\]$','',m['name']).strip()
        for s in m['selections']:
            pl=s.get('player')
            if not pl:
                if m['name']=='Handicap' and s['name'].startswith(h): cands_h.append((s['price'],float(re.findall(r'[-+][\d.]+',s['name'])[-1]),m['name']))
                if m['name']=='Total Points' and s['name'].startswith('Over'): cands_t.append((s['price'],float(s['name'].split()[1])))
                continue
            st=MAP.get(base)
            if not st: continue
            mt=re.match(r'^(\d+)\+$',s['name']); mo=re.match(r'^(Over|Under) ([\d.]+)$',s['name'])
            if mt: rows.append(dict(jugador=pl,stat=st,tipo='hito',lado='Más',linea=float(mt.group(1)),cuota=s['price']))
            elif mo: rows.append(dict(jugador=pl,stat=st,tipo='ou',lado='Más' if mo.group(1)=='Over' else 'Menos',linea=float(mo.group(2)),cuota=s['price']))
    if cands_h: sp=min(cands_h,key=lambda x:abs(x[0]-1.9))[1]
    if cands_t: tt=min(cands_t,key=lambda x:abs(x[0]-1.9))[1]
    L=pd.DataFrame(rows).drop_duplicates(['jugador','stat','tipo','lado','linea'])
    return L,sp,tt
def ajustar_mercado(L):
    L=L.copy(); L['m_aj']=np.nan
    ou=L[L.tipo=='ou']; key=['jugador','stat','linea']
    tot=(1/ou.cuota).groupby([ou[k] for k in key]).transform('sum'); nl=ou.groupby(key).lado.transform('nunique')
    L.loc[ou.index,'m_aj']=np.where(nl==2,(1/ou.cuota)/tot,(1/ou.cuota)/1.06)
    hi=L.tipo=='hito'; c=L.loc[hi,'cuota']; L.loc[hi,'m_aj']=np.minimum((1/c)/np.where(c<=1.40,1.08,np.where(c<=1.60,1.10,1.15)),0.99)
    L['umbral']=[int(l) if t=='hito' else int(math.floor(l))+1 for t,l in zip(L.tipo,L.linea)]
    return L
def sim_partido(L,H,eh,ea,sp,tt,rng,variant='base'):
    G=H.dropna(subset=['pts']).groupby(['fecha','equipo','rival']).pts.sum().reset_index()
    def tp(eq):
        g=G[G.equipo==eq].tail(10); r=[G[(G.fecha==f)&(G.equipo==o)].pts.sum() for f,o in zip(g.fecha,g.rival)]
        return float(np.mean(g.pts.values+np.array(r))) if len(g) else np.nan
    base_tot=0.5*(tp(eh)+tp(ea)); pace_b=tt/base_tot if (tt and base_tot==base_tot) else 1.0
    pace=pace_b*rng.uniform(0.94,1.06,N); marg=rng.normal(-(sp or 0),13.9,N); fac=rng.normal(1,0.08,N)
    blow=np.clip((np.abs(marg)-15)/15*0.25,0,0.25)
    out={}
    for k,Lk in L.groupby('k'):
        g=H[(H.k==k)&(H.no_jugo==0)].dropna(subset=['min']); g=g[g['min']>0]
        if len(g)<3: continue
        mb=0.5*g['min'].tail(3).mean()+0.5*g['min'].tail(10).mean(); r15=g.tail(15); mh=np.maximum(r15['min'].values,1)
        tit=H[(H.k==k)].titular.tail(5).mean()
        mins=np.clip(rng.normal(mb,3,N),0,48)
        if tit>=0.5 and variant!='noblow': mins=mins*(1-blow)
        idx=rng.integers(0,len(r15),N)
        for st in Lk.stat.unique():
            val=np.zeros(N)
            for cpt in COMP.get(st,[st]):
                rg=r15[cpt].values/mh; rate=0.5*rg[idx]+0.5*rg.mean()
                mult=pace*fac if cpt in('reb','ast') else pace
                if variant=='nopace': mult=fac if cpt in('reb','ast') else 1.0
                lam=np.nan_to_num(rate*mins*mult)
                val+=rng.poisson(np.maximum(lam,0))
            out[(k,st)]=val
    p=[]
    for r in L.itertuples():
        v=out.get((r.k,r.stat))
        if v is None: p.append(np.nan); continue
        pm=(v>=r.umbral).mean(); p.append(pm if r.lado=='Más' else 1-pm)
    return np.array(p),pace_b
if __name__=='__main__':
    variant=sys.argv[1] if len(sys.argv)>1 else 'base'
    files=sorted(glob.glob('/home/claude/betano-cuotas/data/2026-1*/*_nba_completo.json'))
    games={}
    for f in files:
        d=json.load(open(f)); gen=pd.Timestamp(d['generado'])
        for p in d['partidos']:
            if '(' in p['name'] or ' - ' not in p['name']: continue
            st=pd.Timestamp(p['startTime'])
            if gen>=st: continue
            if p['name'] not in FULL and any(t not in FULL for t in p['name'].split(' - ')): continue
            key=(p['name'],p['startTime'])
            if key not in games or games[key][0]<gen: games[key]=(gen,f,p)
    rng=np.random.default_rng(SEED); allr=[]
    for (name,stt),(gen,f,p) in sorted(games.items(),key=lambda x:x[0][1]):
        fecha=(pd.Timestamp(stt)-pd.Timedelta(hours=5)).strftime('%Y-%m-%d')
        if fecha>'2026-12-18': continue
        h,a=name.split(' - '); eh,ea=FULL[h],FULL[a]
        H=B[B.fecha<fecha]; R=B[(B.fecha==fecha)&(B.equipo.isin([eh,ea]))&(B.no_jugo==0)]
        if len(R)==0: continue
        L,sp,tt=lineas(p,gen)
        if len(L)==0: continue
        L=ajustar_mercado(L); L['k']=L.jugador.map(nm)
        L=L[L.k.isin(R.k)]  # solo quienes jugaron
        L['p_sim'],pace=sim_partido(L,H,eh,ea,sp,tt,rng,variant)
        res=R.set_index('k')
        L['valor']=[res.loc[k,s] if k in res.index and not isinstance(res.loc[k,s],pd.Series) else np.nan for k,s in zip(L.k,L.stat)]
        L['y']=np.where(L.lado=='Más',(L.valor>=L.umbral),(L.valor<L.umbral)).astype(float); L.loc[L.valor.isna(),'y']=np.nan
        L['partido']=name; L['fecha']=fecha; L['corte']=str(gen); L['fuente']=os.path.basename(f); L['pace']=pace
        allr.append(L)
    T=pd.concat(allr); T.to_csv(f'/home/claude/w/bt/bt_{variant}.csv',index=False)
    print(variant,'lineas',len(T),'con resultado',T.y.notna().sum(),'partidos',T.partido.nunique(),'fechas',T.fecha.nunique(),T.fecha.min(),T.fecha.max())
