"""Alarmas 19/12 · control NBA 2.2. Sin exenciones por nombre: la alarma de equipo se aplica a todo jugador del equipo
afectado que no esté ya en estado crítico. Los nombres que aparecen abajo son ESTADOS de entrada (reporte oficial 16:30 ET
o bloqueos manuales documentados), nunca excepciones que levanten una alarma."""
import pandas as pd
from test import COMP, D, NEWDEN
CRIT={'Norman Powell':'Questionable (reporte 16:30 ET)','Tre Jones':'Questionable','Wendell Carter Jr.':'Questionable','Matisse Thybulle':'Questionable',
      'Rui Hachimura':'debut en DEN','Derrick Jones Jr.':'debut en DEN','Kris Dunn':'debut en DEN','Jrue Holiday':'vuelve tras 3+ partidos'}
TEAMIMP={'CHI','LAL','DEN','ORL','POR','DAL','ATL'}      # equipos con baja/regreso clave sin resolver
TEAM_MATERIAL={'CHI'}                                       # reporte final pendiente: nunca se levanta
PLIMP={'Brandon Miller':'golpe en la cabeza, 17 min el 18/12','Coby White':'no jugó el 18/12 sin causa','Moussa Diabate':'16 min el 18/12 sin causa',
       'Nic Claxton':'posible titular por J. Smith (doubtful)','Santi Aldama':'rol nuevo sin P.J. Washington'}
MANUAL_IMP={'Christian Anderson':'vuelve Coby White (su 23 del 18/12 fue sin él)'}
MANUAL_CRIT={'Collin Sexton':'FRECUENCIA 3/4 sobre 20.5 PRA sin Luka vs SIMULACIÓN 82% bajo (ventana L15)'}
def ncomp(p,team):
    if p in NEWDEN: return 0
    return int(D[(D.jugador==p)&(D.fecha.isin(set(COMP.get(team,([],[],[]))[0])))].shape[0])
def estados(E, team_min=None, near_rule='orig', model_new=False):
    """team_min: None = alarma de equipo sin levantar; k = se levanta con >=k comparables (escenario, no validación).
    near_rule: 'orig' (2+ casos a <=1 en L10 en toda línea), 'amplia' (exenta hito<3 y O/U<2.5), 'estricta' (exenta solo O/U 0.5 y hito 1+)."""
    E=E.copy(); nc={}; st=[]; why=[]
    for r in E.itertuples():
        crit=[]; imp=[]
        if r.player in CRIT: crit.append(CRIT[r.player])
        if r.player in MANUAL_CRIT: crit.append('manual: '+MANUAL_CRIT[r.player])
        if r.team=='CHI' and r.stat in('pts','pra','pa','pr','triples','ast','reb','ra'): crit.append('uso CHI pendiente del reporte final')
        if r.team=='ORL' and r.player in('Goga Bitadze','Nikola Vucevic'): crit.append('minutos dependen de Carter Jr. (Q)')
        if model_new and r.noest: crit.append('NO ESTIMABLE: ceros sin previa')
        if r.player in PLIMP: imp.append('individual: '+PLIMP[r.player])
        if r.player in MANUAL_IMP: imp.append('manual: '+MANUAL_IMP[r.player])
        if r.team in TEAMIMP and r.player not in CRIT:      # SIN exención por nombre
            k=(r.player,r.team)
            if k not in nc: nc[k]=ncomp(r.player,r.team)
            if team_min is None or r.team in TEAM_MATERIAL or nc[k]<team_min: imp.append(f'equipo {r.team} (n_comp={nc[k]})')
        exc={'orig':False,'amplia':(r.kind=='hito' and r.line<3) or (r.kind=='ou' and r.line<2.5),
             'estricta':(r.kind=='ou' and r.line==0.5) or (r.kind=='hito' and r.line==1)}[near_rule]
        if r.near10>=2 and not exc: imp.append(f'cercanía ({r.near10} en L10)')
        st.append('crítica' if crit else ('importante' if imp else 'limpia')); why.append(crit+imp)
    E['estado']=st; E['alarmas']=why; return E
