"""Registro de cortes de Betano usados por NBA EXP (dos cortes diferenciados).

- `comun_1645`: la captura diaria de Prop Lab (rama prop-lab, ~16:45 Chile), leída desde la copia propia del espejo.
  Es el corte que comparten los dos sistemas para evaluarse sobre las mismas líneas.
- `analisis`: la captura que pide Análisis Deportivo cuando se solicita un análisis (flujo `cuotas.yml` de main,
  disparado a mano), también leída desde la copia propia del espejo.

Uso:  python3 herramientas/cortes.py <tipo: comun_1645|analisis> <ruta_copia.json.gz> [nota]
El corte se identifica por la huella del archivo original. No se aceptan dos registros del mismo archivo.
"""
import collections, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from comun import RAIZ, Registro, cargar_json, leer_copia, sha256_bytes, ahora_utc, iso, rel, CHILE

CAMPOS = ['id', 'registrado_utc', 'tipo', 'origen', 'commit', 'ruta_origen', 'ruta_copia', 'sha256', 'generado',
          'partidos', 'partidos_no_iniciados', 'selecciones_jugador', 'en_horario', 'nota']
RUTA = os.path.join(RAIZ, 'registros', 'cortes.csv')
TIPOS = {'comun_1645': 'prop-lab', 'analisis': 'main'}


def registro():
    return Registro(RUTA, CAMPOS)


def resumen_captura(datos):
    import json
    d = json.loads(datos)
    gen = iso(d['generado'])
    ps = [p for p in d['partidos'] if '(' not in p['name']]
    no_ini = sum(iso(p['startTime']) > gen for p in ps)
    sel = sum(1 for p in ps for m in p['markets'] for s in m['selections'] if s.get('player'))
    return d['generado'], len(ps), no_ini, sel


def registrar(tipo, ruta_copia, nota=''):
    if tipo not in TIPOS:
        raise SystemExit(f'tipo debe ser uno de {list(TIPOS)}')
    log = {r['ruta_copia']: r for r in Registro(os.path.join(RAIZ, 'datos', 'espejo_log.csv'), []).leer()}
    rc = rel(ruta_copia)
    if rc not in log:
        raise SystemExit('el corte debe ser una copia registrada en datos/espejo_log.csv')
    e = log[rc]
    if e['origen'] != TIPOS[tipo]:
        raise SystemExit(f'un corte {tipo} debe venir de la rama {TIPOS[tipo]}')
    datos = leer_copia(ruta_copia)
    h = sha256_bytes(datos)
    if h != e['sha256']:
        raise SystemExit('la copia no coincide con la huella del espejo')
    gen, n, no_ini, sel = resumen_captura(datos)
    g = iso(gen).astimezone(CHILE)
    en_horario = (tipo != 'comun_1645') or (16 * 60 + 30 <= g.hour * 60 + g.minute <= 17 * 60 + 59)
    fila = dict(id=f'corte-{h[:16]}', registrado_utc=ahora_utc().isoformat(), tipo=tipo, origen=e['origen'],
                commit=e['commit'], ruta_origen=e['ruta_origen'], ruta_copia=rc, sha256=h, generado=gen, partidos=n,
                partidos_no_iniciados=no_ini, selecciones_jugador=sel, en_horario=en_horario, nota=nota)
    return registro().agregar([fila])


if __name__ == '__main__':
    ac, rech = registrar(sys.argv[1], sys.argv[2], ' '.join(sys.argv[3:]))
    print('corte registrado' if ac else f'no registrado: {rech}')
