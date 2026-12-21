"""Prueba de la tarea diaria del corte común con un origen git FALSO (sin red) y una copia temporal de la rama.
Usa la captura real de Prop Lab del 20/12 19:00 y los box scores de la auditoría; la hora se simula solo dentro de la
copia temporal. Ejecutar desde la raíz:  python3 -B tests/test_tarea.py
"""
import csv, glob, json, os, re, shutil, subprocess, sys, tempfile
RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RES = []


def ok(n, c):
    RES.append((n, bool(c))); print(('OK    ' if c else 'FALLA ') + n)


def sh(*a, cwd=None, env=None):
    return subprocess.run(a, cwd=cwd, env=env, capture_output=True, text=True)


tmp = tempfile.mkdtemp(dir=tempfile.gettempdir())
rama = os.path.join(tmp, 'rama'); shutil.copytree(RAIZ, rama, ignore=shutil.ignore_patterns('.git', '__pycache__'))
# registros vacíos en la copia (la prueba no depende de lo ya registrado)
for p in ['registros/cortes.csv', 'registros/tareas_corte_comun.csv', 'registros/exp2/predicciones_exp2.csv',
          'liquidaciones/exp2/liquidaciones.csv', 'datos/espejo_log.csv']:
    if os.path.exists(os.path.join(rama, p)):
        os.remove(os.path.join(rama, p))
shutil.rmtree(os.path.join(rama, 'datos', 'prop_lab'), ignore_errors=True); shutil.rmtree(os.path.join(rama, 'datos', 'main'), ignore_errors=True)

# origen falso con ramas prop-lab y main
orig = os.path.join(tmp, 'origen'); os.makedirs(orig)
env = dict(os.environ, GIT_AUTHOR_DATE='2026-12-20T19:05:00-03:00', GIT_COMMITTER_DATE='2026-12-20T19:05:00-03:00',
           GIT_AUTHOR_NAME='t', GIT_AUTHOR_EMAIL='t@t', GIT_COMMITTER_NAME='t', GIT_COMMITTER_EMAIL='t@t')
sh('git', 'init', '-q', '-b', 'main', cwd=orig)
open(os.path.join(orig, 'x'), 'w').write('main'); sh('git', 'add', '.', cwd=orig); sh('git', 'commit', '-qm', 'main', cwd=orig, env=env)
sh('git', 'checkout', '-q', '-b', 'prop-lab', cwd=orig)
import gzip
cap = gzip.decompress(open(os.path.join(RAIZ, 'datos/prop_lab/betano/2026-12-20/1900_nba_completo.json.gz'), 'rb').read())
os.makedirs(os.path.join(orig, 'data/2026-12-20')); os.makedirs(os.path.join(orig, 'data/registro'))
os.makedirs(os.path.join(orig, 'data/referencia')); os.makedirs(os.path.join(orig, 'data/estadisticas'))
open(os.path.join(orig, 'data/2026-12-20/1900_nba_completo.json'), 'wb').write(cap)
open(os.path.join(orig, 'data/ultimo_nba.json'), 'wb').write(cap)
json.dump({'eventos_api_12h': 7}, open(os.path.join(orig, 'data/referencia/ultimo_nba_props.json'), 'w'))
shutil.copy(os.path.join(RAIZ, 'paquetes/auditoria_2026-12-20/AUDITORIA_NBA_2026-12-20/datos/jugadores_partidos.csv'),
            os.path.join(orig, 'data/estadisticas/jugadores_partidos.csv'))
open(os.path.join(orig, 'data/motor_ultimo_PROHIBIDO.json'), 'w').write('{}')
sh('git', 'add', '.', cwd=orig); sh('git', 'commit', '-qm', 'prop-lab sin marca', cwd=orig, env=env)
fuente = os.path.join(tmp, 'fuente'); sh('git', 'clone', '-q', '--no-single-branch', orig, fuente)


def correr(ahora, *extra):
    e = dict(os.environ, NBAEXP_SIMULAR_AHORA=ahora)
    r = sh(sys.executable, '-B', 'herramientas/tarea_corte_comun.py', fuente, '--hoy', '2026-12-20', *extra, cwd=rama, env=e)
    return r.returncode, r.stdout + r.stderr


def bit():
    p = os.path.join(rama, 'registros/tareas_corte_comun.csv')
    return list(csv.DictReader(open(p))) if os.path.exists(p) else []


c, out = correr('2026-12-20T19:10:00-03:00')
ok('1. sin marca de Prop Lab: espera (código 3) y no registra nada', c == 3 and not bit())

open(os.path.join(orig, 'data/registro/corridas_diarias.csv'), 'w').write(
    'fecha,hora,estado,evento,run_id,partidos_betano,props_motor,filas_registradas_hoy,eventos_odds_api_12h,saldo_creditos,detalle,alertas_cobertura\n'
    '2026-12-20,19:02:00,incompleta,schedule,1,6,0,0,7,333,motor no es de hoy,\n')
sh('git', 'commit', '-qam', 'x', cwd=orig, env=env); sh('git', 'add', '.', cwd=orig); sh('git', 'commit', '-qm', 'marca incompleta', cwd=orig, env=env)
c, out = correr('2026-12-20T19:10:00-03:00')
ok('2. marca incompleta: espera reintentos de Prop Lab (código 3)', c == 3 and not bit())

with open(os.path.join(orig, 'data/registro/corridas_diarias.csv'), 'a') as f:
    f.write('2026-12-20,19:20:00,ok,schedule,2,6,4000,2600,7,333,,\n')
sh('git', 'add', '.', cwd=orig); sh('git', 'commit', '-qm', 'marca ok', cwd=orig, env=env)
c, out = correr('2026-12-20T19:30:00-03:00')
b = bit()
ok(f'3. marca ok: registra (código {c}, estado {b[-1]["estado"] if b else "-"})', c == 0 and b and b[-1]['estado'] == 'ok')
f = b[-1] if b else {}
ok(f"4. cobertura parcial detectada ({f.get('cobertura')})", f.get('cobertura', '').startswith('parcial: 6 de 7'))
ok(f"5. M2 y EXP 2 registraron ({f.get('m2_aceptadas')} y {f.get('exp2_aceptadas')} líneas)", int(f.get('m2_aceptadas') or 0) > 0 and int(f.get('exp2_aceptadas') or 0) > 0)
ok(f"6. exclusiones y motivos quedan en la bitácora ({f.get('exp2_exclusiones')})", 'no_elegible' in f.get('exp2_exclusiones', '') and f.get('liquidaciones'))
cortes = list(csv.DictReader(open(os.path.join(rama, 'registros/cortes.csv'))))
ok('7. corte común registrado una vez desde la copia propia', len(cortes) == 1 and cortes[0]['tipo'] == 'comun_1645'
   and os.path.exists(os.path.join(rama, cortes[0]['ruta_copia'])))
n_m2 = len(list(csv.DictReader(open(os.path.join(rama, 'registros/m2/predicciones_m2.csv')))))
c, out = correr('2026-12-20T19:40:00-03:00')
n_m2b = len(list(csv.DictReader(open(os.path.join(rama, 'registros/m2/predicciones_m2.csv')))))
ok('8. segunda ejecución del día: ya_hecho, sin duplicados', c == 0 and '"ya_hecho"' in out and n_m2 == n_m2b and len(bit()) == 1)
log = list(csv.DictReader(open(os.path.join(rama, 'datos/espejo_log.csv'))))
ok('9. el espejo no copió rutas prohibidas ni marcas de Prop Lab', not [r for r in log if 'motor' in r['ruta_origen'] or 'registro' in r['ruta_origen']])
r = sh(sys.executable, '-B', 'herramientas/verificar.py', cwd=rama)
ok('10. verificar.py en la copia: ' + r.stdout.strip().splitlines()[-1], r.returncode == 0)

# 11. con todos los partidos iniciados: nada registrable y estado terminal
shutil.rmtree(os.path.join(rama, 'registros')); shutil.copytree(os.path.join(RAIZ, 'registros'), os.path.join(rama, 'registros'))
for p in ['registros/cortes.csv', 'registros/tareas_corte_comun.csv', 'registros/exp2/predicciones_exp2.csv']:
    if os.path.exists(os.path.join(rama, p)): os.remove(os.path.join(rama, p))
c, out = correr('2026-12-20T23:30:00-03:00')
b = bit()
ok(f"11. partidos ya iniciados: no se registran ({b[-1]['estado'] if b else '-'}, {b[-1]['m2_motivos'] if b else ''})",
   c == 0 and b and b[-1]['estado'] == 'sin_lineas_vigentes' and b[-1]['m2_aceptadas'] == '0')

# 12. sin red de pago: ningún módulo importa clientes HTTP ni menciona las APIs de pago
codigo = ''.join(open(p).read() for p in glob.glob(os.path.join(RAIZ, 'herramientas', '*.py')) + glob.glob(os.path.join(RAIZ, 'modelos', '*', '*.py')))
ok('12. sin llamadas a Apify ni The Odds API', not re.search(r'import (requests|urllib|http\.client)|apify\.com|the-odds-api\.com', codigo))

# 13. la hora simulada está prohibida fuera de una copia temporal
r = sh(sys.executable, '-B', '-c', 'import sys; sys.path.insert(0,"herramientas"); import comun; comun.ahora_utc()', cwd=RAIZ,
       env=dict(os.environ, NBAEXP_SIMULAR_AHORA='2026-12-01T00:00:00Z'))
ok('13. no se puede simular la hora en la rama real', r.returncode != 0 and 'prohibida' in r.stderr)

shutil.rmtree(tmp, ignore_errors=True)
print(f'{sum(c for _, c in RES)}/{len(RES)} pruebas OK'); sys.exit(0 if all(c for _, c in RES) else 1)
