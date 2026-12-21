"""Modelo NBA de props (reutilizable). v1.3 base y correcciones de la prueba del 19/12.
Base: minutos 50% L3 + 50% L10 (sd 3), tasas por minuto bootstrap de los últimos 15 encogidas 50% a la media,
ritmo = total Betano / promedio de totales de los equipos (±6%), margen Normal(spread,13.9) con recorte de hasta 25%
a titulares (>=28 min) si |margen|>15, factor común reb/ast por partido. Final = 0.35*sim + 0.65*Betano ajustado.
Correcciones (flags):
  smooth: triples/robos/tapones/pérdidas con Gamma-Poisson; previa = partidos de la temporada anteriores a los últimos 15
          (equivale a 300 min); si hay ceros en los 15 y no hay previa (>=150 min) -> NO ESTIMABLE.
  role:   minutos/tasas mezclados con partidos comparables (mismos ausentes clave / presentes clave) si n>=3.
Solo usa filas de box score con fecha < fecha del partido (control de fuga)."""
import re, math, numpy as np, pandas as pd
MAP={'Total Points':'pts','Total Rebounds':'reb','Total Assists':'ast','Total Three Point Shots Scored':'triples',
'Total Points, Rebounds and Assists':'pra','Total Rebounds and Assists':'ra','Total Points and Rebounds':'pr',
'Total Points and Assists':'pa','Total Steals':'rob','Total Blocks':'tap','Total Turnovers':'perd','Total Steals and Blocks':'sb'}
STATS=['pts','reb','ast','triples','rob','tap','perd']
def parse_lines(p):
    rows=[]
    for m in p['markets']:
        base=re.sub(r'\s*\[.*\]$','',m['name']).strip(); stat=MAP.get(base)
        if not stat: continue
        for s in m['selections']:
            if not s.get('player'): continue
            nm=s['name']; mt=re.match(r'^(\d+)\+$',nm); mo=re.match(r'^(Over|Under) ([\d.]+)$',nm)
            if mt: rows.append(dict(player=s['player'],stat=stat,kind='hito',side='Más',line=int(mt.group(1)),price=s['price']))
            elif mo: rows.append(dict(player=s['player'],stat=stat,kind='ou',side='Más' if mo.group(1)=='Over' else 'Menos',line=float(mo.group(2)),price=s['price']))
    df=pd.DataFrame(rows)
    return df.drop_duplicates(subset=['player','stat','kind','side','line']) if len(df) else df
def main_lines(p,home):
    """Hándicap y total principales: la línea con precios más parejos."""
    spread=None; total=None; best=9
    for m in p['markets']:
        if m['name']=='Handicap':
            for s in m['selections']:
                mo=re.match(r'^(.*) ([+-][\d.]+)$',s['name'])
                if not mo: continue
                if abs(s['price']-1.91)<best: best=abs(s['price']-1.91); sp=float(mo.group(2)); spread=abs(sp)
    best=9
    for m in p['markets']:
        if m['name']=='Total Points':
            for s in m['selections']:
                if s.get('player'): continue
                mo=re.match(r'^Over ([\d.]+)$',s['name'])
                if mo and abs(s['price']-1.91)<best: best=abs(s['price']-1.91); total=float(mo.group(1))
    return spread,total
def bet_adj(r,Lg):
    c=r.price; imp=1/c
    if r.kind=='hito': return min(imp/(1.08 if c<=1.40 else (1.10 if c<=1.60 else 1.15)),0.99)
    o=Lg[(Lg.player==r.player)&(Lg.stat==r.stat)&(Lg.kind=='ou')&(Lg.line==r.line)&(Lg.side!=r.side)]
    return imp/(imp+1/o.price.iloc[0]) if len(o) else imp/1.06
def comparables(Dt_team, out_key, present_key):
    g=sorted(Dt_team.fecha.unique()); played={f:set(Dt_team[(Dt_team.fecha==f)&(Dt_team.no_jugo==0)].jugador) for f in g}
    return [f for f in g if all(a not in played[f] for a in out_key) and all(p in played[f] for p in present_key)]
def simulate_game(lines, Dprev, teams, spread, total, seed, NS=20000, minshift=0.0, smooth=False, role=False, comp=None):
    """Devuelve dict jugador -> dict(sim, mbase, team, h, ncomp, noest). comp: dict equipo -> lista de fechas comparables."""
    rng=np.random.default_rng(seed); D=Dprev[Dprev.no_jugo==0]
    tp=D.groupby(['partido_id','equipo']).pts.sum().reset_index(); gt=tp.groupby('partido_id').pts.sum().rename('gt')
    tt=tp.join(gt,on='partido_id').groupby('equipo').gt.mean()
    pace=total/np.mean([tt.get(teams[0],total),tt.get(teams[1],total)])
    absm=np.abs(rng.normal(spread,13.9,NS)); z=rng.normal(0,1,NS); pacev=pace*rng.normal(1,0.06,NS)
    cache={}
    for p in sorted(set(lines.player)):
        h=D[D.jugador==p].sort_values('fecha')
        if len(h)<3: continue
        team=h.equipo.iloc[-1]
        if team not in teams: continue        # jugador cambiado de equipo sin muestra: fuera
        l15=h.tail(15); w=np.ones(len(l15)); mbase=0.5*h.tail(3)['min'].mean()+0.5*h.tail(10)['min'].mean(); nc=0
        if role and comp is not None:
            cf=set(comp.get(team,[])); hc=h[h.fecha.isin(cf)]; nc=len(hc)
            if nc>=3: mbase=0.5*mbase+0.5*hc['min'].mean(); w=np.where(l15.fecha.isin(cf),3.0,1.0)
        mins=np.clip(rng.normal(mbase+minshift,3.0,NS),0,48)
        if mbase>=28: mins=mins*(1-np.clip((absm-15)/60,0,0.25))
        idx=rng.choice(len(l15),NS,p=w/w.sum()); mm=np.where(l15['min'].values<=0,1,l15['min'].values)
        sim={}; noest=[]
        for s in STATS:
            if smooth and s in('triples','rob','tap','perd'):
                S=l15[s].sum(); M=l15['min'].sum(); early=h.iloc[:-15] if len(h)>15 else h.iloc[0:0]; Me=early['min'].sum()
                if Me>=150: a=S+(early[s].sum()/Me)*300; b=M+300
                elif S>0: a=S+0.5; b=M
                else: noest.append(s); a=0.5; b=M
                lam=rng.gamma(a,1/b,NS)*mins*(pacev if s=='triples' else 1); sim[s]=rng.poisson(np.clip(lam,0,None)); continue
            rates=l15[s].values/mm; r=0.5*rates[idx]+0.5*np.average(rates,weights=w)
            lam=r*mins*(pacev if s in('pts','reb','ast','triples') else 1)
            if s=='reb': lam=lam*(1-0.10*z)
            if s=='ast': lam=lam*(1+0.06*z)
            lam=np.clip(lam,0,None)
            sim[s]=np.maximum(0,np.round(rng.normal(lam,np.sqrt(2.2*lam+1e-9)))) if s=='pts' else rng.poisson(lam)
        sim['pra']=sim['pts']+sim['reb']+sim['ast']; sim['ra']=sim['reb']+sim['ast']; sim['pr']=sim['pts']+sim['reb']; sim['pa']=sim['pts']+sim['ast']; sim['sb']=sim['rob']+sim['tap']
        if 'rob' in noest or 'tap' in noest: noest.append('sb')
        cache[p]=dict(sim=sim,mbase=mbase,team=team,h=h,ncomp=nc,noest=noest)
    return cache
def hitf(kind,side,line):
    if kind=='hito': return lambda x: x>=line
    return (lambda x: x>line) if side=='Más' else (lambda x: x<line)
