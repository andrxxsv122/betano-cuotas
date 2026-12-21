"""Copias propias, en modo lectura, de datos ORIGINALES de las ramas `prop-lab` y `main` de andrxxsv122/betano-cuotas.

Uso:  python3 herramientas/espejo.py <clon_git_local> <origen: prop-lab|main> <ref/commit>

- Lee los archivos con `git cat-file` en el commit indicado: no hace checkout, no escribe en el clon de origen,
  no hace push, no llama a ninguna API (el clon se obtiene antes con `git fetch` público, sin credenciales).
- Copia solo datos originales (capturas de Betano, cuotas crudas de The Odds API, box scores y tiros de ESPN,
  lesiones de ESPN). Nunca copia salidas derivadas (motor, registro, backtest, debates, panel).
- Archivos con fecha en la ruta = inmutables: se copian una vez; si reaparecen con otro contenido se guardan
  aparte (sufijo con la huella) y el log marca `conflicto`. Archivos que cambian (box scores, lesiones/ultimo.json)
  = instantáneas: se guarda una copia nueva solo cuando cambia la huella.
- Todo se guarda comprimido (gzip determinista); la huella registrada es la del archivo ORIGINAL sin comprimir.
- Cada copia queda en `datos/espejo_log.csv` (registro de solo agregar con cadena SHA-256).
"""
import os, re, subprocess, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from comun import RAIZ, Registro, guardar_gz, sha256_bytes, ahora_utc, PROHIBIDOS_PROP_LAB

CAMPOS = ['id', 'copiado_utc', 'origen', 'commit', 'commit_fecha', 'ruta_origen', 'ruta_copia', 'tipo', 'estado', 'bytes', 'sha256']
LOG = os.path.join(RAIZ, 'datos', 'espejo_log.csv')

FECHA = r'\d{4}-\d{2}-\d{2}'
REGLAS = {
    'prop-lab': [
        (re.compile(rf'^data/({FECHA})/(\d{{4}}_nba_[a-z_]+\.json)$'), 'inmutable', 'datos/prop_lab/betano/{0}/{1}.gz'),
        (re.compile(rf'^data/lesiones/({FECHA})/(\d{{4}}\.json)$'), 'inmutable', 'datos/prop_lab/lesiones/{0}/{1}.gz'),
        (re.compile(rf'^data/referencia/({FECHA})/(\d{{4}}_nba_[a-z_]+\.json)$'), 'inmutable', 'datos/prop_lab/odds_api_crudo/{0}/{1}.gz'),
        (re.compile(r'^data/estadisticas/(jugadores_partidos\.csv|jugadores_partidos_tiros\.csv|partidos_guardados\.json|tiros_guardados\.json)$'), 'instantanea', 'datos/prop_lab/estadisticas/{0}'),
        (re.compile(r'^data/lesiones/(ultimo\.json)$'), 'instantanea', 'datos/prop_lab/lesiones/instantaneas/{0}'),
    ],
    'main': [
        (re.compile(rf'^data/({FECHA})/(\d{{4}}_nba_(?:completo|resumen)\.json)$'), 'inmutable', 'datos/main/betano/{0}/{1}.gz'),
    ],
}


def git(clon, *a, binario=False):
    r = subprocess.run(['git', '-C', clon, *a], capture_output=True, check=True)
    return r.stdout if binario else r.stdout.decode().strip()


def destino_instantanea(base, commit, fecha):
    nombre, ext = os.path.splitext(base)
    return f'{nombre}/{fecha[:19].replace(":", "").replace("-", "").replace("T", "_")}_{commit[:8]}{ext}.gz'


def espejar(clon, origen, ref, simular=False):
    if origen not in REGLAS:
        raise SystemExit('origen debe ser prop-lab o main')
    commit = git(clon, 'rev-parse', ref)
    cfecha = git(clon, 'show', '-s', '--format=%cI', commit)
    reg = Registro(LOG, CAMPOS)
    previas = reg.leer()
    por_sha = {(r['origen'], r['ruta_origen'], r['sha256']) for r in previas}
    ultima_inst = {}
    for r in previas:
        if r['tipo'] == 'instantanea' and r['origen'] == origen:
            ultima_inst[r['ruta_origen']] = r['sha256']
    rutas = git(clon, 'ls-tree', '-r', '--name-only', commit).splitlines()
    filas, n_ign = [], 0
    for ruta in rutas:
        if ruta.startswith(PROHIBIDOS_PROP_LAB):
            continue
        for rx, tipo, plantilla in REGLAS[origen]:
            m = rx.match(ruta)
            if not m:
                continue
            datos = git(clon, 'cat-file', 'blob', f'{commit}:{ruta}', binario=True)
            h = sha256_bytes(datos)
            if (origen, ruta, h) in por_sha:
                n_ign += 1; break
            estado = 'nuevo'
            if tipo == 'inmutable':
                dest = plantilla.format(*m.groups())
                if any(r['origen'] == origen and r['ruta_origen'] == ruta for r in previas):
                    estado = 'conflicto'
                    dest = dest[:-3] + f'.{h[:12]}.gz'
            else:
                if ultima_inst.get(ruta) == h:
                    n_ign += 1; break
                dest = destino_instantanea(plantilla.format(*m.groups()), commit, cfecha)
            if not simular:
                guardar_gz(datos, os.path.join(RAIZ, dest))
            filas.append(dict(id=f'{origen}|{ruta}|{h}', copiado_utc=ahora_utc().isoformat(), origen=origen, commit=commit,
                              commit_fecha=cfecha, ruta_origen=ruta, ruta_copia=dest, tipo=tipo, estado=estado,
                              bytes=len(datos), sha256=h))
            break
    if simular:
        return filas, n_ign
    ac, rech = reg.agregar(filas)
    return ac, rech, n_ign, commit


if __name__ == '__main__':
    clon, origen, ref = sys.argv[1:4]
    ac, rech, ign, commit = espejar(clon, origen, ref)
    print(f'{origen} @ {commit[:12]}: copiados {ac}, ya presentes {ign}, rechazados {len(rech)}')
    ok, msg = Registro(LOG, CAMPOS).verificar(); print('log:', msg)
