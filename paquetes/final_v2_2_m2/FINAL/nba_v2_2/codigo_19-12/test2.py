# Prueba aislada 19/12 (corte Betano 18:40 CL). Misma semilla 20261219, 20.000 iteraciones.
import pandas as pd, numpy as np, math, json, sys, os
SEED=20261219; NS=20000
L=pd.read_csv('lineas.csv'); L=L[L.kind!='otro'].copy()
DALL=pd.read_csv('/home/claude/pl/data/estadisticas/jugadores_partidos.csv')
D=DALL[DALL.no_jugo==0].copy()
D['ra']=D.reb+D.ast; D['pr']=D.pts+D.reb; D['pa']=D.pts+D.ast; D['sb']=D.rob+D.tap
GAMES={'Charlotte Hornets - Portland Trail Blazers':dict(teams=('CHA','POR'),spread=4.5,total=213.5),
'Atlanta Hawks - Orlando Magic':dict(teams=('ATL','ORL'),spread=4.5,total=215.5),
'Dallas Mavericks - Chicago Bulls':dict(teams=('DAL','CHI'),spread=6.5,total=227.5),
'Denver Nuggets - Los Angeles Lakers':dict(teams=('DEN','LAL'),spread=7.5,total=231.5)}
tp=D.groupby(['partido_id','equipo']).pts.sum().reset_index()
gt=tp.groupby('partido_id').pts.sum().rename('gt'); tp=tp.join(gt,on='partido_id'); team_tot=tp.groupby('equipo').gt.mean()
LAL_NOLUKA={'2026-10-28','2026-11-08','2026-12-10','2026-12-14'}
# --- reporte oficial 16:30 ET (18:30 CL) ---
OUT={'CHA':['Kon Knueppel'],'POR':['Damian Lillard','Shaedon Sharpe','Vit Krejci'],'ATL':['Jalen Johnson','CJ McCollum','Aaron Wiggins','Mouhamed Gueye','Asa Newell'],
'ORL':['Paolo Banchero','Franz Wagner','Jonathan Isaac','Noah Penda'],'DAL':['Kyrie Irving','P.J. Washington','Dereck Lively II','Jett Howard','Tarik Biberovic'],
'CHI':['Caleb Wilson'],'DEN':['Trevon Brazile','Aaron Gordon'],'LAL':['Luka Doncic','Bronny James']}
Q={'CHI':['Norman Powell','Tre Jones','Noa Essengue','Jalen Smith'],'ORL':['Wendell Carter Jr.'],'LAL':['Matisse Thybulle','Adou Thiero'],'DAL':['Sergio de Larrea']}
NEWDEN={'Rui Hachimura','Derrick Jones Jr.','Kris Dunn'}
def comparables(t):
    x=DALL[DALL.equipo==t]; g=sorted(x.fecha.unique()); pl=D[D.equipo==t]
    req_abs=[];req_pres=[]
    for p,h in pl.groupby('jugador'):
        h=h.sort_values('fecha').tail(10); m=h['min'].mean()
        if p in OUT.get(t,[]):
            if m>=15: req_abs.append(p)
        elif p in Q.get(t,[]): pass
        elif m>=20 and len(h)>=3: req_pres.append(p)
    played={f:set(pl[pl.fecha==f].jugador) for f in g}
    comp=[f for f in g if all(a not in played[f] for a in req_abs) and all(p in played[f] for p in req_pres)]
    return comp,req_abs,req_pres
COMP={t:comparables(t) for t in OUT}
def run(model_new, minshift, comp_on=True, smooth_on=True):
    rng=np.random.default_rng(SEED); cache={}
    for gm,g in GAMES.items():
        pace=g['total']/np.mean([team_tot[g['teams'][0]],team_tot[g['teams'][1]]])
        margin=rng.normal(g['spread'],13.9,NS); absm=np.abs(margin)
        zgame=rng.normal(0,1,NS); pacev=pace*rng.normal(1,0.06,NS)
        for p in sorted(set(L[L.game==gm].player)):
            h=D[D.jugador==p].sort_values('fecha')
            if len(h)<3: continue
            team=h.equipo.iloc[-1]
            if p in NEWDEN: team='DEN'
            l15=h.tail(15).copy(); w=np.ones(len(l15))
            m3=h.tail(3)['min'].mean(); m10=h.tail(10)['min'].mean(); mbase=0.5*m3+0.5*m10
            ncomp=0; compmean=None
            if not model_new:
                if team=='LAL':
                    w=np.where(l15.fecha.isin(LAL_NOLUKA),3.0,1.0)
                    nl=h[h.fecha.isin(LAL_NOLUKA)]['min']
                    if len(nl)>=2: mbase=0.5*mbase+0.5*nl.mean()
            elif comp_on:
                comp=set(COMP.get(team,([],[],[]))[0]) if p not in NEWDEN else set()
                hc=h[h.fecha.isin(comp)]; ncomp=len(hc)
                if ncomp>=3:
                    compmean=hc['min'].mean(); mbase=0.5*mbase+0.5*compmean
                    w=np.where(l15.fecha.isin(comp),3.0,1.0)
            mins=np.clip(rng.normal(mbase+minshift,3.0,NS),0,48)
            if mbase>=28: mins=mins*(1-np.clip((absm-15)/60,0,0.25))
            idx=rng.choice(len(l15),NS,p=w/w.sum())
            mm=l15['min'].values; mm=np.where(mm<=0,1,mm)
            sim={}; noest=[]
            for s in ['pts','reb','ast','triples','rob','tap','perd']:
                rates=l15[s].values/mm
                if model_new and smooth_on and s in('triples','rob','tap','perd'):
                    S=l15[s].sum(); M=l15['min'].sum()
                    early=h.iloc[:-15] if len(h)>15 else h.iloc[0:0]
                    Me=early['min'].sum()
                    if Me>=150: a=S+(early[s].sum()/Me)*300; b=M+300
                    elif S>0: a=S+0.5; b=M
                    else: noest.append(s); a=0.5; b=M
                    lamr=rng.gamma(a,1/b,NS)
                    lam=lamr*mins*(pacev if s=='triples' else 1)
                    sim[s]=rng.poisson(np.clip(lam,0,None)); continue
                mean_r=np.average(rates,weights=w); r=0.5*rates[idx]+0.5*mean_r
                lam=r*mins*(pacev if s in('pts','reb','ast','triples') else 1)
                if s=='reb': lam=lam*(1-0.10*zgame)
                if s=='ast': lam=lam*(1+0.06*zgame)
                lam=np.clip(lam,0,None)
                sim[s]=np.maximum(0,np.round(rng.normal(lam,np.sqrt(2.2*lam+1e-9)))) if s=='pts' else rng.poisson(lam)
            sim['pra']=sim['pts']+sim['reb']+sim['ast']; sim['ra']=sim['reb']+sim['ast']
            sim['pr']=sim['pts']+sim['reb']; sim['pa']=sim['pts']+sim['ast']; sim['sb']=sim['rob']+sim['tap']
            if 'rob' in noest or 'tap' in noest: noest.append('sb')
            cache[p]=dict(sim=sim,mbase=mbase,team=team,h=h,ncomp=ncomp,noest=noest)
    return cache
def bet_adj(r,Lg):
    c=r.price; imp=1/c
    if r.kind=='hito': return min(imp/(1.08 if c<=1.40 else (1.10 if c<=1.60 else 1.15)),0.99)
    o=Lg[(Lg.player==r.player)&(Lg.stat==r.stat)&(Lg.kind=='ou')&(Lg.line==r.line)&(Lg.side!=r.side)]
    return imp/(imp+1/o.price.iloc[0]) if len(o) else imp/1.06
def evaluate(model_new,comp_on=True,smooth_on=True):
    C0=run(model_new,0,comp_on,smooth_on); Clo=run(model_new,-2.5,comp_on,smooth_on); Chi=run(model_new,2.5,comp_on,smooth_on); out=[]
    for r in L.itertuples():
        c=C0[r.player]; h=c['h']
        if r.kind=='hito': thr=r.line; hit=lambda x: x>=thr
        elif r.side=='Más': hit=lambda x: x>r.line
        else: hit=lambda x: x<r.line
        ps=float(np.mean(hit(c['sim'][r.stat]))); pl=float(np.mean(hit(Clo[r.player]['sim'][r.stat]))); ph=float(np.mean(hit(Chi[r.player]['sim'][r.stat])))
        padv=ph if r.side=='Menos' else pl
        hv=h[r.stat].values; l10=hv[-10:]
        near=int(sum(abs(x-r.line)<=1 for x in l10))
        b=bet_adj(r,L[L.game==r.game]); fin=0.35*ps+0.65*b; fadv=0.35*padv+0.65*b
        out.append(dict(game=r.game,player=r.player,stat=r.stat,kind=r.kind,side=r.side,line=r.line,price=r.price,team=c['team'],
            mbase=round(c['mbase'],1),ncomp=c['ncomp'],noest=r.stat in c['noest'],sim=ps,sim_adv=padv,bet=b,final=fin,final_adv=fadv,impl=1/r.price,
            edge=fin-1/r.price,edge_cons=fadv-1/r.price,hits10=int(sum(hit(x) for x in l10)),near10=near,last_hit=bool(hit(hv[-1])),n=len(hv)))
    return pd.DataFrame(out)
if __name__=='__main__':
    evaluate(True,True,False).to_pickle('E_comp_only.pkl'); evaluate(True,False,True).to_pickle('E_smooth_only.pkl'); print('ok')
