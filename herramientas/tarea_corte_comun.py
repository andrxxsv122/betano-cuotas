"""Tarea diaria del corte común (16:55 Chile): registra M2 y NBA EXP 2 sobre la captura diaria de Prop Lab.

Uso:  python3 herramientas/tarea_corte_comun.py <clon_fuente> [--hoy AAAA-MM-DD] [--esperar-min N] [--final]

Pasos (sin APIs de pago; solo git público y cómputo local):
 0. Si la bitácora ya tiene hoy un estado terminal (ok, sin_partidos), no hace nada (`ya_hecho`).
 1. Actualiza el clon de solo lectura (`git fetch` de prop-lab) y lee la marca diaria de Prop Lab
    (`data/registro/corridas_diarias.csv`, solo como metadato operativo: no es entrada predictiva).
    - Sin marca de hoy o con marca `incompleta`: espera (reintentos de Prop Lab 17:05 y 17:25, respaldo 17:40).
    - `sin_partidos`: lo registra y termina.
    - `ok`: sigue.
 2. Identifica la foto diaria: `data/ultimo_nba.json` de prop-lab (el cierre la restaura) y su copia con hora en
    `data/<hoy>/HHMM_nba_completo.json` (misma huella). Comprueba fecha de hoy y partidos = los de la marca, y
    compara con los eventos de The Odds API de las próximas 12 h (dato ya descargado por Prop Lab, sin gasto nuevo).
 3. Copias propias (espejo) de prop-lab (el corte de análisis de main lo copia la sesión manual). Liquidación diaria de M2, NBA EXP 2 y v1.3 con los box scores
    ya disponibles.
 4. Registra el corte `comun_1645`, corre M2 y NBA EXP 2. Los registros rechazan partidos iniciados y IDs repetidos.
 5. Escribe una fila en `registros/tareas_corte_comun.csv` con cobertura, exclusiones, errores y motivos.

Códigos de salida: 0 = terminado (ok, sin_partidos, ya_hecho, o registro de no disponible con --final);
3 = todavía no disponible, reintentar; 1 = error (también queda en la bitácora).
"""
import argparse, csv, io, json, os, subprocess, sys, time, traceback
AQUI = os.path.dirname(os.path.abspath(__file__))
RAIZ = os.path.dirname(AQUI)
for p in ['herramientas', 'modelos/m2', 'modelos/exp2']:
    sys.path.insert(0, os.path.join(RAIZ, p))
from comun import Registro, sha256_bytes, ahora_utc, iso, CHILE

CAMPOS = ['id', 'fecha', 'inicio_utc', 'fin_utc', 'estado', 'motivo', 'prop_lab_commit', 'marca_estado', 'marca_hora',
          'archivo_origen', 'sha256', 'generado', 'partidos_betano', 'eventos_odds_api_12h', 'cobertura',
          'partidos_no_iniciados', 'id_corte', 'm2_lineas', 'm2_aceptadas', 'm2_rechazadas', 'm2_motivos',
          'exp2_lineas', 'exp2_aceptadas', 'exp2_rechazadas', 'exp2_motivos', 'exp2_exclusiones',
          'liquidaciones', 'errores']
BITACORA = os.path.join(RAIZ, 'registros', 'tareas_corte_comun.csv')
TERMINALES = {'ok', 'sin_partidos', 'sin_lineas_vigentes'}
MARCAS_PROP_LAB = {'ok', 'sin_partidos'}


def bitacora():
    return Registro(BITACORA, CAMPOS)


def git(clon, *a, binario=False, check=True):
    r = subprocess.run(['git', '-C', clon, *a], capture_output=True, check=check)
    return r.stdout if binario else r.stdout.decode().strip()


def leer_rama(clon, ref, ruta):
    try:
        return git(clon, 'cat-file', 'blob', f'{ref}:{ruta}', binario=True)
    except subprocess.CalledProcessError:
        return None


def marca_de_hoy(clon, ref, hoy):
    b = leer_rama(clon, ref, 'data/registro/corridas_diarias.csv')
    if not b:
        return None
    filas = [m for m in csv.DictReader(io.StringIO(b.decode('utf-8'))) if m['fecha'] == hoy]
    if not filas:
        return None
    term = [m for m in filas if m['estado'] in MARCAS_PROP_LAB]
    return (term or filas)[-1]


def foto_diaria(clon, ref, hoy):
    ult = leer_rama(clon, ref, 'data/ultimo_nba.json')
    if ult is None:
        return None, 'no existe data/ultimo_nba.json'
    h = sha256_bytes(ult)
    gen = json.loads(ult).get('generado', '')
    if not gen or iso(gen).astimezone(CHILE).date().isoformat() != hoy:
        return None, f'la foto diaria no es de hoy (generado {gen})'
    rutas = [r for r in git(clon, 'ls-tree', '-r', '--name-only', ref, f'data/{hoy}/').splitlines()
             if r.endswith('_nba_completo.json')]
    for r in rutas:
        if sha256_bytes(leer_rama(clon, ref, r)) == h:
            return dict(ruta=r, sha256=h, generado=gen, datos=json.loads(ult)), ''
    return None, 'no hay copia con hora idéntica a la foto diaria'


def eventos_api(clon, ref):
    b = leer_rama(clon, ref, 'data/referencia/ultimo_nba_props.json')
    try:
        return json.loads(b).get('eventos_api_12h') if b else None
    except Exception:
        return None


def correr(clon, hoy, final=False):
    t0 = ahora_utc()
    previas = [r for r in bitacora().leer() if r['fecha'] == hoy]
    if any(r['estado'] in TERMINALES for r in previas):
        return 0, dict(estado='ya_hecho')
    fila = {c: '' for c in CAMPOS}
    fila.update(fecha=hoy, inicio_utc=t0.isoformat())
    errores, motivo = [], ''
    try:
        git(clon, 'fetch', '-q', '--depth', '5', 'origin', '+refs/heads/prop-lab:refs/remotes/origin/prop-lab')
        ref = git(clon, 'rev-parse', 'origin/prop-lab')
        fila['prop_lab_commit'] = ref
        m = marca_de_hoy(clon, ref, hoy)
        if m:
            fila.update(marca_estado=m['estado'], marca_hora=m['hora'])
        if not m or m['estado'] not in MARCAS_PROP_LAB:
            motivo = 'sin marca diaria de Prop Lab' if not m else f"marca {m['estado']}: {m.get('detalle', '')[:200]}"
            if not final:
                return 3, dict(estado='esperando', motivo=motivo)
            fila.update(estado='no_disponible', motivo=motivo)
            return 0, _cerrar(fila, errores)
        if m['estado'] == 'sin_partidos':
            fila.update(estado='sin_partidos', motivo='Prop Lab: sin partidos hoy')
            return 0, _cerrar(fila, errores)
        foto, err = foto_diaria(clon, ref, hoy)
        if not foto:
            if not final:
                return 3, dict(estado='esperando', motivo=err)
            fila.update(estado='no_disponible', motivo=err)
            return 0, _cerrar(fila, errores)
        d = foto['datos']
        ps = [p for p in d['partidos'] if '(' not in p['name']]
        api = eventos_api(clon, ref)
        ahora = ahora_utc()
        fila.update(archivo_origen=foto['ruta'], sha256=foto['sha256'], generado=foto['generado'],
                    partidos_betano=len(ps), eventos_odds_api_12h=api if api is not None else '',
                    partidos_no_iniciados=sum(iso(p['startTime']) > ahora for p in ps))
        if str(len(ps)) != str(m.get('partidos_betano', len(ps))):
            errores.append(f"partidos en la foto ({len(ps)}) distintos de la marca ({m.get('partidos_betano')})")
        sin_props = [p['name'] for p in ps if not any(s.get('player') for mk in p['markets'] for s in mk['selections'])]
        if sin_props:
            errores.append(f'partidos sin props de jugador: {sin_props}')
        fila['cobertura'] = ('completa' if api is not None and len(ps) >= int(api) else
                             f'parcial: {len(ps)} de {api} eventos (tope de 6 por captura u otra causa)' if api is not None
                             else 'sin referencia de cartelera')
        # 3. copias propias y liquidación diaria
        import espejo, liquidar, cortes, correr_m2, correr_exp2
        espejo.espejar(clon, 'prop-lab', ref)
        liq = {}
        for mod in ('m2', 'exp2', 'v13'):
            try:
                r = liquidar.liquidar(mod); liq[mod] = r['conteo']
            except Exception as e:
                errores.append(f'liquidación {mod}: {e}')
        fila['liquidaciones'] = json.dumps(liq, ensure_ascii=False)
        # 4. corte común + modelos
        fecha_dir = foto['ruta'].split('/')[1]; nombre = foto['ruta'].split('/')[2]
        copia = os.path.join(RAIZ, 'datos', 'prop_lab', 'betano', fecha_dir, nombre + '.gz')
        existentes = [c for c in cortes.registro().leer() if c['sha256'] == foto['sha256']]
        if not existentes:
            cortes.registrar('comun_1645', copia, 'tarea diaria 16:55')
        c = [c for c in cortes.registro().leer() if c['sha256'] == foto['sha256']][0]
        fila['id_corte'] = c['id']
        r2 = correr_m2.correr(c['id'])
        fila.update(m2_lineas=r2['lineas'], m2_aceptadas=r2['aceptadas'], m2_rechazadas=r2['rechazadas'],
                    m2_motivos='; '.join(r2['motivos']))
        try:
            r3 = correr_exp2.correr(c['id'])
            fila.update(exp2_lineas=r3['lineas_exp2'], exp2_aceptadas=r3['aceptadas'], exp2_rechazadas=r3['rechazadas'],
                        exp2_motivos='; '.join(r3['motivos']), exp2_exclusiones=json.dumps(r3['exclusiones_eventos']))
        except SystemExit as e:
            errores.append(f'EXP 2: {e}')
        if int(r2['aceptadas']) == 0 and int(fila['exp2_aceptadas'] or 0) == 0:
            fila.update(estado='sin_lineas_vigentes', motivo='ninguna línea registrable (partidos iniciados o ya registrados)')
        else:
            fila.update(estado='ok', motivo='registrado' if not errores else 'registrado con observaciones')
        return 0, _cerrar(fila, errores)
    except Exception as e:
        errores.append(f'{type(e).__name__}: {e}')
        traceback.print_exc()
        fila.update(estado='error', motivo='excepción')
        _cerrar(fila, errores)
        return 1, fila


def _cerrar(fila, errores):
    fila['fin_utc'] = ahora_utc().isoformat()
    fila['errores'] = ' | '.join(errores)
    fila['id'] = f"{fila['fecha']}|{fila['estado']}|{fila['inicio_utc']}"
    bitacora().agregar([fila])
    return fila


if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('clon'); ap.add_argument('--hoy'); ap.add_argument('--esperar-min', type=float, default=0)
    ap.add_argument('--final', action='store_true')
    a = ap.parse_args()
    hoy = a.hoy or ahora_utc().astimezone(CHILE).date().isoformat()
    fin = time.time() + 60 * a.esperar_min
    while True:
        cod, info = correr(a.clon, hoy, final=a.final)
        if cod != 3 or time.time() + 120 > fin:
            break
        print('esperando:', info.get('motivo')); time.sleep(120)
    print(json.dumps(info, ensure_ascii=False, default=str, indent=1)); sys.exit(cod)
