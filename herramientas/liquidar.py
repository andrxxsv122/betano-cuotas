"""Liquidaciones separadas de las predicciones (M2, NBA EXP 2, v1.3). Nunca toca los registros de predicción.

Uso:  python3 herramientas/liquidar.py <m2|exp2|v13> [instantanea_box.csv.gz]

- Fuente: box scores originales de ESPN (copia propia del espejo; por defecto la instantánea más reciente).
  No usa resultados ni estados de liquidación de Prop Lab.
- Reglas: hito N+ gana si valor ≥ N; Más gana si valor > línea; Menos gana si valor < línea (prórroga incluida,
  como en el box score). Jugador con no_jugo = 1 o 0 minutos = `anulada`. Partido sin box = pendiente (no se escribe).
  Partido con box pero jugador ausente o nombre ambiguo = `por_verificar` (se reintenta con otra instantánea).
- Registro de solo agregar con cadena SHA-256 en `liquidaciones/<modelo>/liquidaciones.csv`. Una predicción con
  estado final (`liquidada` o `anulada`) no se vuelve a liquidar.
"""
import collections, io, os, sys
import datetime as dt
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from comun import RAIZ, Registro, leer_copia, sha256_bytes, ahora_utc, iso, nm
sys.path.insert(0, os.path.join(RAIZ, 'modelos', 'exp2'))
import pandas as pd
from exp2 import equipos_partido, preparar_box

VERSION = 'liq-1.0'
CAMPOS = ['id', 'liquidado_utc', 'modelo', 'id_prediccion', 'version_liquidacion', 'box_fuente', 'box_sha256',
          'fecha_et', 'partido', 'jugador', 'jugador_id_box', 'mercado', 'tipo', 'lado', 'linea', 'valor_real',
          'resultado', 'estado', 'motivo']
REGISTROS = {'m2': 'registros/m2/predicciones_m2.csv', 'exp2': 'registros/exp2/predicciones_exp2.csv',
             'v13': 'registros/v13/predicciones_v13.csv'}
FINALES = {'liquidada', 'anulada'}


def reg_liq(modelo):
    return Registro(os.path.join(RAIZ, 'liquidaciones', modelo, 'liquidaciones.csv'), CAMPOS)


def ultima_box():
    log = Registro(os.path.join(RAIZ, 'datos', 'espejo_log.csv'), []).leer()
    c = [r for r in log if r['ruta_origen'] == 'data/estadisticas/jugadores_partidos.csv']
    return max(c, key=lambda r: iso(r['commit_fecha']))['ruta_copia']


def fecha_et(inicio):
    return (iso(inicio).astimezone(dt.timezone.utc) - dt.timedelta(hours=5)).date().isoformat()


def gana(v, tipo, lado, linea):
    if tipo == 'hito':
        return int(v >= linea)
    return int(v > linea) if lado == 'Más' else int(v < linea)


def liquidar(modelo, box_copia=None, ahora=None):
    ahora = ahora or ahora_utc()
    box_copia = box_copia or ultima_box()
    datos = leer_copia(os.path.join(RAIZ, box_copia)); bsha = sha256_bytes(datos)
    b = preparar_box(pd.read_csv(io.BytesIO(datos)))
    b['k'] = b.jugador.map(nm)
    preds = Registro(os.path.join(RAIZ, REGISTROS[modelo]), []).leer()
    R = reg_liq(modelo); previas = R.leer()
    finales = {r['id_prediccion'] for r in previas if r['estado'] in FINALES}
    hechos = {r['id'] for r in previas}
    filas, cont = [], collections.Counter()
    cache = {}
    for p in preds:
        if p['id'] in finales:
            cont['ya_final'] += 1; continue
        if iso(p['inicio']) > ahora:
            cont['no_iniciado'] += 1; continue
        fe = fecha_et(p['inicio'])
        key = (fe, p['partido'])
        if key not in cache:
            teams = equipos_partido(p['partido'])
            g = b[(b.fecha == fe) & (b.equipo.isin(teams))]
            cache[key] = g if g.equipo.nunique() == 2 else None
        g = cache[key]
        if g is None:
            cont['pendiente_sin_box'] += 1; continue
        if p.get('jugador_id'):
            m = g[g.jugador_id.astype(str) == str(p['jugador_id'])]
        else:
            m = g[g.k == nm(p['jugador'])]
        base = dict(liquidado_utc=ahora.isoformat(), modelo=modelo, id_prediccion=p['id'], version_liquidacion=VERSION,
                    box_fuente=box_copia, box_sha256=bsha, fecha_et=fe, partido=p['partido'], jugador=p['jugador'],
                    mercado=p['mercado'], tipo=p['tipo'], lado=p['lado'], linea=p['linea'])
        if len(m) != 1:
            f = dict(base, jugador_id_box='', valor_real='', resultado='', estado='por_verificar',
                     motivo='jugador ausente del box' if len(m) == 0 else 'nombre ambiguo')
        else:
            r = m.iloc[0]
            if int(r.no_jugo) == 1 or not (r['min'] > 0):
                f = dict(base, jugador_id_box=int(r.jugador_id), valor_real='', resultado='', estado='anulada', motivo='no jugó')
            else:
                v = float(r[p['mercado']])
                f = dict(base, jugador_id_box=int(r.jugador_id), valor_real=v,
                         resultado=gana(v, p['tipo'], p['lado'], float(p['linea'])), estado='liquidada', motivo='')
        f['id'] = f"{p['id']}|{bsha[:12]}"
        if f['id'] in hechos:
            cont['sin_cambios'] += 1; continue
        filas.append(f); cont[f['estado']] += 1
    ac, rech = R.agregar(filas)
    return dict(modelo=modelo, box=box_copia, agregadas=ac, rechazadas=len(rech), conteo=dict(cont), cadena=R.verificar()[1])


if __name__ == '__main__':
    import json
    print(json.dumps(liquidar(*sys.argv[1:3]), indent=1, ensure_ascii=False))
