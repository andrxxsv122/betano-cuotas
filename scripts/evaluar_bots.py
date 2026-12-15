"""Mide a los bots con los debates guardados en el panel y el registro liquidado.

Uso: python3 scripts/evaluar_bots.py <archivo de db_list de la colección debates> "<fecha y hora Chile>" [registro_panel.json]
Escribe data/registro/bots.json y, si se da, agrega la clave "bots" al registro.json del panel.
Votos: ronda 2 si existe, si no ronda 1. Juez: su campo voto (o el veredicto del texto) y su "pr" si lo dio.
"Conservador" (con) se reemplazó por "Modelo propio" (mod) el 15/12/2026; sus votos viejos siguen contando.
"""
import json, csv, sys, re, os
F = sys.argv[1]
PANEL = sys.argv[3] if len(sys.argv) > 3 else None
NOM = {"pre": "Precio", "rac": "Rachas", "reg": "Regresión", "min": "Minutos y rol", "riv": "Rival", "var": "Varianza",
       "cal": "Calidad de datos", "dia": "Abogado del diablo", "con": "Conservador (hasta 15/12)", "mod": "Modelo propio",
       "agr": "Agresivo", "juez": "Juez"}
rows={}
for r in csv.DictReader(open('data/registro/props.csv')):
    if r['resultado'] in('ganada','perdida'):
        rows[(r['fecha_et'],r['jugador'],r['stat'],float(r['linea']),r['lado'])]=r
docs=[json.loads(l) for l in open(F) if l.strip()]
casos=[]
for d in docs:
    x=d['data']
    if x.get('tipo')!='prop':continue
    k=(x.get('fecha_et'),x.get('jugador'),x.get('stat'),float(x.get('linea') or 0),x.get('lado'))
    r=rows.get(k)
    if not r:continue
    votos=x.get('votos_r2') or x.get('votos_r1') or {}
    j=x.get('juez') or {}
    jv=j.get('voto')
    if not jv:
        t=j.get('texto','')
        jv='A FAVOR' if re.search(r'\b(Valor|Buena)\b',t[:200]) and 'No apostar' not in t[:200] else ('EN CONTRA' if 'No apostar' in t[:200] else 'PASAR')
    o=x.get('origen','')
    orig='tarea diaria' if 'tarea' in o else ('Claude' if 'laude' in o or 'claude' in d['id'] else 'usuario')
    casos.append(dict(id=d['id'],jug=x['jugador'],stat=x['stat'],linea=x['linea'],lado=x['lado'],res=r['resultado'],valor=r['valor_real'],juez_pr=j.get('pr'),cuota=float(x.get('cuota') or r['cuota']),votos=votos,juez=jv,origen=orig))
def agg(cs,orig):
    out=[]
    for b in NOM:
        if b=='mod' and not any('mod' in c['votos'] for c in cs) and orig!='todos': continue
        n=g=0;pr=[];u=0;ec=eca=pa=0
        for c in cs:
            if b=='juez': v=c['juez'];p=c.get('juez_pr')
            else:
                vv=c['votos'].get(b) or {};v=vv.get('v');p=vv.get('pr')
            w=c['res']=='ganada'
            if v=='A FAVOR':
                n+=1;g+=w;u+=(c['cuota']-1) if w else -1
                if p is not None:pr.append(p)
            elif v=='EN CONTRA':
                ec+=1;eca+=(not w)
            else: pa+=1
        out.append(dict(bot=NOM[b],id=b,origen=orig,n=n,pct=round(100*g/n,1) if n else None,prob_media=round(sum(pr)/len(pr),1) if pr else None,unidades=round(u,2),en_contra_n=ec,en_contra_acierta=eca,pasar=pa))
    return sorted(out,key=lambda z:-z['n'])
res=dict(generado=sys.argv[2],nota="Votos A FAVOR liquidados por bot (ronda 2 si existe; si no, ronda 1). Juez: su campo voto si existe; si no, Valor/Buena = a favor, No apostar = en contra, Precio justo = pasar. Muestra muy chica.",
 casos=[[c['id'],c['jug'],c['stat'],c['linea'],c['lado'],c['res'],c['valor']] for c in casos],bots=agg(casos,'todos'),
 por_origen={o:agg([c for c in casos if c['origen']==o],o) for o in ('usuario','Claude','tarea diaria')})
json.dump(res,open('data/registro/bots.json','w'),ensure_ascii=False,indent=1)
if PANEL:
    reg=json.load(open(PANEL))
    reg['bots']=[{k:z[k] for k in('bot','n','pct','prob_media','unidades')} for z in res['bots'] if z['n'] or z['id']!='con']
    json.dump(reg,open(PANEL,'w'),ensure_ascii=False)
print(len(casos),'ganadas',sum(c['res']=='ganada' for c in casos))
for c in casos[-6:]:print(c['id'],c['jug'],c['res'],c['valor'],c['juez'])
for z in res['bots']:print(z)
print('TAREA');[print(z) for z in res['por_origen']['tarea diaria']]
