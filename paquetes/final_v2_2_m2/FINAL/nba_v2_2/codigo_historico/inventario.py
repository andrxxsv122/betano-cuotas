"""Inventario de cortes Betano NBA prepartido y selección de un corte por juego (el último antes del inicio)."""
import json, glob, os, collections, pandas as pd
from datetime import datetime, timezone, timedelta
TEAMS={'Atlanta Hawks':'ATL','Boston Celtics':'BOS','Brooklyn Nets':'BKN','Charlotte Hornets':'CHA','Chicago Bulls':'CHI','Cleveland Cavaliers':'CLE','Dallas Mavericks':'DAL','Denver Nuggets':'DEN','Detroit Pistons':'DET','Golden State Warriors':'GS','Houston Rockets':'HOU','Indiana Pacers':'IND','Los Angeles Clippers':'LAC','LA Clippers':'LAC','Los Angeles Lakers':'LAL','Memphis Grizzlies':'MEM','Miami Heat':'MIA','Milwaukee Bucks':'MIL','Minnesota Timberwolves':'MIN','New Orleans Pelicans':'NO','New York Knicks':'NY','Oklahoma City Thunder':'OKC','Orlando Magic':'ORL','Philadelphia 76ers':'PHI','Phoenix Suns':'PHX','Portland Trail Blazers':'POR','Sacramento Kings':'SAC','San Antonio Spurs':'SA','Toronto Raptors':'TOR','Utah Jazz':'UTAH','Washington Wizards':'WSH'}
def main(raw='raw', box='/home/claude/pl/data/estadisticas/jugadores_partidos.csv', out='work'):
    os.makedirs(out,exist_ok=True)
    B=pd.read_csv(box); bx=B.groupby(['fecha','equipo']).size().reset_index()[['fecha','equipo']]
    have=set(zip(bx.fecha,bx.equipo))
    rows=[]
    for f in sorted(glob.glob(f'{raw}/data/*/*nba_completo.json')):
        d=json.load(open(f)); gen=datetime.fromisoformat(d['generado'])
        for p in d['partidos']:
            st=datetime.fromisoformat(p['startTime'].replace('Z','+00:00'))
            nprops=sum(1 for m in p['markets'] for s in m['selections'] if s.get('player'))
            h,a=[x.strip() for x in p['name'].split(' - ')]
            et=(st-timedelta(hours=5)).date().isoformat()   # fecha EE. UU. (ET) del partido
            rows.append(dict(file=f,generado=gen.isoformat(),start=st.isoformat(),name=p['name'],home=TEAMS.get(h),away=TEAMS.get(a),fecha_us=et,
                             mins_antes=round((st-gen).total_seconds()/60,1),nprops=nprops,box=(et,TEAMS.get(h)) in have and (et,TEAMS.get(a)) in have))
    I=pd.DataFrame(rows); I.to_csv(f'{out}/inventario_capturas.csv',index=False)
    pre=I[(I.mins_antes>0)&(I.nprops>0)]
    cut=pre.sort_values('generado').groupby(['name','start']).tail(1).sort_values('start')
    cut.to_csv(f'{out}/cortes_elegidos.csv',index=False)
    return I,cut
if __name__=='__main__':
    I,cut=main()
    print('capturas-partido:',len(I),'| prepartido con props:',int(((I.mins_antes>0)&(I.nprops>0)).sum()),'| juegos únicos con corte:',len(cut),'| con box score final:',int(cut.box.sum()))
    print('sin mapeo de equipo:',I[I.home.isna()|I.away.isna()].name.unique()[:5])
    print(cut.groupby('fecha_us').agg(juegos=('name','size'),con_box=('box','sum'),min_antes_mediana=('mins_antes','median')).to_string())
