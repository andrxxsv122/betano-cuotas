"""Recalcula conteos 19/12 sin exenciones por nombre y genera el CSV de oferta completa (control 2.2 §1)."""
import pandas as pd, json, re, math
from alarmas_v2_2 import estados
Eb=pd.read_pickle('E_base.pkl'); En=pd.read_pickle('E_new.pkl')
V={'Base (alarmas originales)':estados(Eb),'+equipo n>=3':estados(Eb,team_min=3),'+cercanía amplia':estados(Eb,near_rule='amplia'),
   '+modelo nuevo':estados(En,model_new=True),'Todo junto (n>=3, amplia)':estados(En,3,'amplia',True),'Estricta (n>=8, 0,5/1+)':estados(En,8,'estricta',True)}
ab={'Charlotte Hornets - Portland Trail Blazers':'CHA–POR','Atlanta Hawks - Orlando Magic':'ATL–ORL','Dallas Mavericks - Chicago Bulls':'DAL–CHI','Denver Nuggets - Los Angeles Lakers':'DEN–LAL'}
rows=[]
for k,E in V.items():
    for g,x in list(E.groupby('game'))+[('TOTAL',E)]:
        c=x[x.estado=='limpia']
        rows.append(dict(variante=k,partido=ab.get(g,g),limpias=len(c),jugadores_limpios=c.player.nunique(),criticas=int((x.estado=='crítica').sum()),
            p72=int((x.final>=0.72).sum()),p72_limpia=int((c.final>=0.72).sum()),p72_adv_limpia=int((c.final_adv>=0.72).sum()),
            e6=int((x.edge_cons>=0.06).sum()),e6_limpia=int((c.edge_cons>=0.06).sum())))
C=pd.DataFrame(rows); C.to_csv('../auditoria/conteos_19-12_v2_2.csv',index=False); print(C.to_string(index=False))
# ---- CSV de oferta completa (jugadores modelados + no modelados + equipo) ----
S=V['Estricta (n>=8, 0,5/1+)']; T=V['Todo junto (n>=3, amplia)']; B=V['Base (alarmas originales)']
d=json.load(open('/home/claude/betano-cuotas/data/ultimo_nba.json')); fuente='Betano repo data/ultimo_nba.json'; hora=d['generado']
allp=pd.read_csv('lineas.csv')
def eqkey(r):
    if r['kind']=='hito': return f"{r['player']}|{r['stat']}|>={int(r['line'])}"
    if r['kind']=='ou': return f"{r['player']}|{r['stat']}|"+(f">={math.floor(r['line'])+1}" if r['side']=='Más' else f"<={math.floor(r['line'])}")
    return ''
out=[]
key=['player','stat','kind','side','line']
Sx=S.set_index(key); Bx=B.set_index(key); Tx=T.set_index(key)
for i,r in allp.iterrows():
    rid=f"NBA-20261219-L{i+1:05d}"; base=dict(ID=rid,fuente=fuente,hora_corte=hora,version='v2_2 (modelo nuevo + alarmas estrictas, sin exenciones por nombre)',partido=r['game'],jugador=r['player'],
        estadistica=r['stat'],periodo='partido completo (incluye prórroga)',tipo=r['kind'],lado=r['side'],umbral=r['line'],cuota=r['price'],equilibrio=1/r['price'],evento_equivalente=eqkey(r))
    k=(r['player'],r['stat'],r['kind'],r['side'],r['line'])
    if r['kind']!='otro' and k in Sx.index:
        s=Sx.loc[k]; b=Bx.loc[k]; t=Tx.loc[k]
        base.update(datos='box scores hasta 18/12; reporte 16:30 ET',estado_alarma=s.estado,causas=';'.join(s.alarmas),revision='automática (sin ficha manual)',
            p_central=s.final,p_adversa=s.final_adv,ventaja_conservadora=s.edge_cons,ventaja_max_formula=0.35+0.65*s.bet-1/r['price'],
            estado_base_original=b.estado,estado_todo_junto=t.estado,
            decision=('VALOR NO DEMOSTRADO' if s.estado!='limpia' else ('PRECIO DESFAVORABLE EN LOS ESCENARIOS PROBADOS' if s.final<1/r['price'] else 'VALOR NO DEMOSTRADO (sin ventaja +6 o sin verificación completa)')))
    else:
        base.update(datos='sin box score comparable para este mercado',estado_alarma='NO MODELADO',causas='mercado sin datos de box score' if r['kind']=='otro' else 'jugador sin muestra',revision='filtrada',decision='NO ESTIMABLE')
    out.append(base)
n=len(out)
for p in d['partidos']:
    for m in p['markets']:
        for s in m['selections']:
            if s.get('player'): continue
            n+=1; out.append(dict(ID=f"NBA-20261219-E{n:05d}",fuente=fuente,hora_corte=hora,version='v2_2',partido=p['name'],jugador='',estadistica=m['name'],periodo='según mercado',tipo='equipo',lado=s['name'],umbral=s.get('line'),cuota=s['price'],equilibrio=1/s['price'],
                datos='sin modelo independiente de equipo',estado_alarma='NO MODELADO',causas='sin modelo de equipo',revision='filtrada',decision='NO ESTIMABLE'))
O=pd.DataFrame(out); O.to_csv('../auditoria/oferta_completa_19-12_v2_2.csv',index=False)
print('filas oferta:',len(O),'| jugador modeladas:',int((O.estado_alarma.isin(['limpia','importante','crítica'])).sum()),'| no modeladas:',int((O.estado_alarma=='NO MODELADO').sum()))
print('por partido y estado:'); print(O.groupby(['partido','estado_alarma']).size().unstack(fill_value=0).to_string())
print('equivalencias 1+ ~ Más 0.5 con dos cuotas:',int(O[O.evento_equivalente!=''].groupby('evento_equivalente').size().gt(1).sum()))
