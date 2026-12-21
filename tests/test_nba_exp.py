"""Pruebas sin red de la rama nba-exp. Nunca escriben en los registros reales (usan carpetas temporales).
Ejecutar desde la raíz:  python3 -B tests/test_nba_exp.py
"""
import csv, datetime as dt, gzip, io, json, os, subprocess, sys, tempfile
RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
for p in ['herramientas', 'modelos/m2', 'modelos/exp2', 'modelos/v13']:
    sys.path.insert(0, os.path.join(RAIZ, p))
import numpy as np, pandas as pd
import comun, cortes, correr_m2, correr_exp2, exp2, liquidar, espejo, registrar_v13

RES = []


def ok(nombre, cond):
    RES.append((nombre, bool(cond))); print(('OK    ' if cond else 'FALLA ') + nombre)


UTC = dt.timezone.utc
td = tempfile.mkdtemp()

# 1-5. registro genérico
R = comun.Registro(os.path.join(td, 'r.csv'), ['id', 'corte', 'inicio', 'p'], prohibidas={'resultado'})
v = comun.validar_antes_del_inicio(dt.datetime(2026, 12, 20, 22, 0, tzinfo=UTC))
base = dict(id='a', corte='2026-12-20T18:00:00-03:00', inicio='2026-12-21T00:00:00Z', p='0.5')
ok('1. acepta fila previa al inicio', R.agregar([base], validar=v) == (1, []))
ok('2. rechaza ID repetido', R.agregar([base], validar=v)[1][0][1] == 'ID repetido')
ok('3. rechaza registro después del inicio',
   R.agregar([dict(base, id='b')], validar=comun.validar_antes_del_inicio(dt.datetime(2026, 12, 21, 1, tzinfo=UTC)))[1][0][1].startswith('registrada'))
try:
    R.agregar([dict(base, id='c', resultado=1)]); ok('4. rechaza columnas de resultado', False)
except ValueError:
    ok('4. rechaza columnas de resultado', True)
txt = open(R.ruta).read().replace(',0.5,', ',0.9,'); open(R.ruta, 'w').write(txt)
ok('5. detecta alteración', R.verificar()[0] is False)

# 6. gzip determinista
a, b2 = os.path.join(td, 'x1.gz'), os.path.join(td, 'x2.gz')
comun.guardar_gz(b'hola' * 1000, a); comun.guardar_gz(b'hola' * 1000, b2)
ok('6. copia comprimida determinista y reversible', open(a, 'rb').read() == open(b2, 'rb').read() and comun.leer_copia(a) == b'hola' * 1000)

# 7. espejo: reglas
rx = [r for r, _, _ in espejo.REGLAS['prop-lab']]
casos_si = ['data/2026-12-21/1645_nba_completo.json', 'data/lesiones/2026-12-21/0458.json', 'data/estadisticas/jugadores_partidos_tiros.csv',
            'data/referencia/2026-12-20/1900_nba_props.json', 'data/lesiones/ultimo.json']
casos_no = ['data/motor/ultimo.json', 'data/registro/props.csv', 'data/backtest/resultado.json', 'data/debates/2026-12-20/veredictos.json',
            'panel/index.html', 'data/2026-12-21/1645_futbol_completo.json']
ok('7. espejo copia solo datos originales', all(any(r.match(c) for r in rx) for c in casos_si)
   and not any(any(r.match(c) for r in rx) and not c.startswith(comun.PROHIBIDOS_PROP_LAB) for c in casos_no))

# 8. EXP 2 reproduce el piloto
r = exp2.reproducir_piloto(); p = pd.read_csv(os.path.join(exp2.PAQ, 'prueba.csv'))
m = p.merge(r, on=['id', 'fecha'], suffixes=('_ref', '_n'), validate='1:1')
ok(f'8. EXP 2 reproduce v2_duo del piloto ({len(m)} líneas, máx. dif {np.abs(m.v2_duo_ref - m.v2_duo_n).max():.1e})',
   len(m) == len(p) and np.abs(m.v2_duo_ref - m.v2_duo_n).max() < 1e-12)

# 9. modelo congelado reproducible
mod = exp2.cargar_modelo(); nuevo = exp2.ajustar(exp2.tabla_piloto())
ok('9. pesos congelados de EXP 2 reproducibles', all(abs(x - y) < 1e-12 for x, y in zip(mod['w'] + mod['media'] + mod['desvio'], nuevo['w'] + nuevo['media'] + nuevo['desvio'])))

# 10. rasgos en vivo = rasgos del piloto
t = pd.read_csv(os.path.join(exp2.PAQ, 'base.csv')).sample(400, random_state=7)
bx = exp2.preparar_box(pd.read_csv(os.path.join(exp2.PAQ, 'box.csv')))
d = exp2.tabla_piloto().set_index('id')
iguales = tot = 0
for e in t.itertuples():
    f = exp2.rasgos_evento(bx, e.fecha, e.jugador_id, e.partido, e.stat, e.umbral)
    if f is None or e.id not in d.index:
        iguales += (f is None) == (e.id not in d.index); tot += 1; continue
    tot += 1; iguales += abs(f['rol'] - d.loc[e.id, 'rol']) < 1e-12 and f['cerca_codigo'] == e.cerca_codigo
ok(f'10. rasgos en vivo = piloto ({iguales}/{tot})', iguales == tot)

# 11-13. extremo a extremo con el corte histórico del 19/12 18:40 (registros temporales, reloj simulado)
cortes.RUTA = os.path.join(td, 'cortes.csv')
correr_m2.REG = os.path.join(td, 'm2.csv'); correr_exp2.REG = os.path.join(td, 'exp2.csv')
copia = os.path.join(RAIZ, 'datos', 'main', 'betano', '2026-12-19', '1840_nba_completo.json.gz')
ac, _ = cortes.registrar('analisis', copia, 'prueba')
c = cortes.registro().leer()[0]
mod_m2, P = correr_m2.predecir_corte(c)
filas = correr_m2.filas_registro(mod_m2, P, mod_m2['fecha_corte'])
piloto = {r['id']: r for r in csv.DictReader(open(os.path.join(comun.M2_DIR, 'registro', 'predicciones_m2.csv')))}
coinc = sum(f['id'] in piloto and float(piloto[f['id']]['p_m2']) == f['p_m2'] for f in filas)
ok(f'11. M2 reproduce IDs y p del registro piloto 19/12 ({coinc}/{len(piloto)})', coinc == len(piloto) == len(filas))
box = espejo.Registro(os.path.join(RAIZ, 'datos', 'espejo_log.csv'), []).leer()
bcopia = [x['ruta_copia'] for x in box if x['ruta_origen'] == 'data/estadisticas/jugadores_partidos.csv'][0]
bb = pd.read_csv(io.BytesIO(comun.leer_copia(os.path.join(RAIZ, bcopia))))
Q, excl = exp2.predecir(mod, P, bb, '2026-12-19')
pares = Q[Q.tipo == 'ou'].pivot_table(index=['evento', 'linea'], columns='lado', values='p_exp2').dropna()
ok(f'12. EXP 2 en vivo: {len(Q)} líneas, Menos = 1 − Más, p en (0,1)', len(Q) > 0 and Q.p_exp2.between(0, 1).all()
   and np.allclose(pares['Más'] + pares['Menos'], 1))
bf = bb.copy(); fut = bf.fecha >= '2026-12-19'; bf.loc[fut, ['pts', 'reb', 'ast', 'titular']] = 0; bf.loc[fut, 'min'] = 40
Q2, _ = exp2.predecir(mod, P, bf, '2026-12-19')
ok(f'13. EXP 2 ignora box del día y posteriores ({int(fut.sum())} filas alteradas, mismas p)', len(Q2) == len(Q) and np.allclose(Q2.p_exp2.values, Q.p_exp2.values))

# 14. anti-reconstrucción: con el reloj real, el corte del 19/12 no se puede registrar
_, rech2 = correr_m2.registro.agregar(correr_m2.REG, filas[:5])
ok('14. reloj real rechaza registrar el 19/12 (no se reconstruye)', len(rech2) == 5 and all(m_ == 'registrada después del inicio' for _, m_ in rech2))

# 15. liquidación: reglas
ok('15. reglas de liquidación', liquidar.gana(10, 'hito', 'Más', 10) == 1 and liquidar.gana(9.5, 'ou', 'Más', 9.5) == 0
   and liquidar.gana(9, 'ou', 'Menos', 9.5) == 1 and liquidar.fecha_et('2026-12-20T03:00:00Z') == '2026-12-19')

# 16. pruebas originales de M2 (13/13) en una copia del paquete
cp = os.path.join(td, 'm2'); subprocess.run(['cp', '-r', comun.M2_DIR, cp], check=True)
out = subprocess.run([sys.executable, '-B', 'tests/test_m2.py'], cwd=cp, capture_output=True, text=True)
ok('16. pruebas originales de M2: ' + out.stdout.strip().splitlines()[-1], out.returncode == 0)

print(f'{sum(c for _, c in RES)}/{len(RES)} pruebas OK'); sys.exit(0 if all(c for _, c in RES) else 1)
