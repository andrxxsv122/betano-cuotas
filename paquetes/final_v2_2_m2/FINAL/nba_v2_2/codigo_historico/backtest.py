"""Comparación histórica: un corte Betano por juego (último antes del inicio), box scores con fecha < fecha del partido."""
import json, sys, os, numpy as np, pandas as pd, hashlib
from multiprocessing import Pool
sys.path.insert(0,os.path.dirname(__file__))
from nba_modelo import *
from inventario import TEAMS
BOX='/home/claude/pl/data/estadisticas/jugadores_partidos.csv'; SEED=20261219
VARIANTS={'base':dict(smooth=False,role=False),'ceros':dict(smooth=True,role=False),'ceros_rol':dict(smooth=True,role=True)}
def proxy_absences(Dprev, team, cut_players):
    """Ausencias clave con datos previos al corte: jugador con >=20 min de media en sus últimos 10, que no jugó el último
    partido del equipo y que no tiene props en el corte. SUPUESTO INFORMADO, no reporte oficial."""
    T=Dprev[Dprev.equipo==team]; 
    if T.empty: return [],[]
    last=T.fecha.max(); pl=T[T.no_jugo==0]
    out=[];pres=[]
    for p,h in pl.groupby('jugador'):
        h=h.sort_values('fecha').tail(10)
        if h['min'].mean()<20 or len(h)<3: continue
        played_last=((T.fecha==last)&(T.jugador==p)&(T.no_jugo==0)).any()
        if not played_last and p not in cut_players: out.append(p)
        elif p in cut_players: pres.append(p)
    return out,pres
def run_game(args):
    gi,row=args
    B=pd.read_csv(BOX); d=json.load(open(row['file']))
    from datetime import datetime
    st=datetime.fromisoformat(row['start'])
    p=[x for x in d['partidos'] if x['name']==row['name'] and datetime.fromisoformat(x['startTime'].replace('Z','+00:00'))==st][0]
    L=parse_lines(p)
    if L.empty: return None
    teams=(row['home'],row['away']); fu=row['fecha_us']
    Dprev=B[B.fecha<fu]                                   # CONTROL DE FUGA: solo antes del día del partido
    assert Dprev.fecha.max()<fu
    spread,total=main_lines(p,row['home'])
    if spread is None or total is None: return None
    cutp=set(L.player); comp={}; absn={}
    for t in teams:
        o,pr=proxy_absences(Dprev,t,cutp); absn[t]=o; comp[t]=comparables(Dprev[Dprev.equipo==t],o,pr) if o else []
    seed=SEED+gi; res={}
    for v,fl in VARIANTS.items():
        res[v]={ms:simulate_game(L,Dprev,teams,spread,total,seed,minshift=ms,comp=comp,**fl) for ms in (0.0,-2.5,2.5)}
    Bday=B[(B.fecha==fu)&(B.equipo.isin(teams))]
    rows=[]
    for r in L.itertuples():
        c0=res['base'][0.0].get(r.player)
        if c0 is None: continue
        bx=Bday[Bday.jugador==r.player]
        played = len(bx)>0 and int(bx.no_jugo.iloc[0])==0
        y=None
        if played:
            v=bx[r.stat].iloc[0] if r.stat in bx else None
            if r.stat=='ra': v=bx.reb.iloc[0]+bx.ast.iloc[0]
            if r.stat=='pr': v=bx.pts.iloc[0]+bx.reb.iloc[0]
            if r.stat=='pa': v=bx.pts.iloc[0]+bx.ast.iloc[0]
            if r.stat=='sb': v=bx.rob.iloc[0]+bx.tap.iloc[0]
            y=int(hitf(r.kind,r.side,r.line)(v))
        b=bet_adj(r,L); hf=hitf(r.kind,r.side,r.line)
        h=c0['h']; hv=h[r.stat].values if r.stat in h else (h.reb+h.ast).values
        if r.stat=='ra': hv=(h.reb+h.ast).values
        if r.stat=='pr': hv=(h.pts+h.reb).values
        if r.stat=='pa': hv=(h.pts+h.ast).values
        if r.stat=='sb': hv=(h.rob+h.tap).values
        l10=hv[-10:]
        out=dict(fecha_us=fu,juego=row['name'],corte=row['generado'],inicio=row['start'],min_antes=row['mins_antes'],equipo=c0['team'],jugador=r.player,
                 mercado=r.stat,tipo=r.kind,lado=r.side,linea=r.line,cuota=r.price,equilibrio=1/r.price,mercado_aj=b,
                 l10_aciertos=int(sum(hf(x) for x in l10)),cerca10=int(sum(abs(x-r.line)<=1 for x in l10)),ultimo_ok=bool(hf(hv[-1])),
                 ausentes_proxy=';'.join(absn[c0['team']]),jugo=played,resultado=y)
        for v in VARIANTS:
            cc={ms:res[v][ms].get(r.player) for ms in (0.0,-2.5,2.5)}
            s0=float(np.mean(hf(cc[0.0]['sim'][r.stat]))); sadv=float(np.mean(hf(cc[2.5 if r.side=='Menos' else -2.5]['sim'][r.stat])))
            out[f'sim_{v}']=s0; out[f'final_{v}']=0.35*s0+0.65*b; out[f'final_adv_{v}']=0.35*sadv+0.65*b
            out[f'noest_{v}']=r.stat in cc[0.0]['noest']; out[f'ncomp_{v}']=cc[0.0]['ncomp']; out[f'mbase_{v}']=round(cc[0.0]['mbase'],1)
        rows.append(out)
    return rows
if __name__=='__main__':
    cut=pd.read_csv('work/cortes_elegidos.csv'); cut=cut[cut.box & cut.home.notna() & cut.away.notna() & (cut.fecha_us<'2026-12-19')].reset_index(drop=True)
    with Pool(2) as pool: R=pool.map(run_game, list(cut.iterrows()))
    rows=[x for r in R if r for x in r]; A=pd.DataFrame(rows); A.to_csv('work/auditoria_historica_lineas.csv',index=False)
    print('juegos',len(cut),'procesados',sum(1 for r in R if r),'lineas',len(A))
