"""Verificación completa de la rama nba-exp (sin red). Termina con código 1 si algo falla.

Uso:  python3 herramientas/verificar.py

1. Paquetes restaurados: cada archivo de los manifiestos originales está presente con su tamaño y SHA-256, salvo los
   excluidos de la publicación (paquetes/EXCLUIDOS.csv, con su huella para contrastar contra el ZIP original).
2. Protocolos congelados: M2 (3e9e2eb7…) y NBA EXP 2 (PROTOCOLO_EXP2.sha256) coinciden con su huella.
3. Registros de predicción: cadena SHA-256 íntegra, sin columnas de resultado, IDs únicos, corte < inicio y
   registro < inicio en todas las filas. El registro M2 conserva intactas las 3.513 filas del 19/12.
4. Liquidaciones y cortes: cadena íntegra; cada liquidación apunta a una predicción existente.
5. Espejo: cada copia existe y su contenido coincide con la huella registrada; nada proviene de rutas prohibidas
   de Prop Lab (motor, registro, backtest, debates, panel).
6. Modelo EXP 2 congelado: huellas de base.csv y box.csv del paquete.
"""
import csv, glob, hashlib, json, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from comun import RAIZ, PAQ, M2_DIR, Registro, leer_copia, sha256_archivo, sha256_bytes, iso, PROHIBIDOS_PROP_LAB

FALLAS = []


def chk(nombre, cond, detalle=''):
    print(('OK    ' if cond else 'FALLA ') + nombre + (f' · {detalle}' if detalle else ''))
    if not cond:
        FALLAS.append(nombre)


def leer(p):
    with open(p, newline='', encoding='utf-8') as f:
        return list(csv.DictReader(f))


def paquetes():
    excl = {(r['paquete'], r['ruta']) for r in leer(os.path.join(PAQ, 'EXCLUIDOS.csv'))}
    for carpeta, base, man in [('auditoria_2026-12-20', 'AUDITORIA_NBA_2026-12-20', 'AUDITORIA_NBA_2026-12-20/MANIFIESTO.csv'),
                               ('final_v2_2_m2', 'FINAL', 'FINAL/MANIFIESTO.csv'),
                               ('nba_exp2_contexto', '', 'MANIFIESTO_GENERADO_2026-12-21.csv'),
                               ('fase1_m2', '', 'MANIFIESTO_GENERADO_2026-12-21.csv')]:
        raiz = os.path.join(PAQ, carpeta, base)
        ok = ex = mal = 0
        for r in leer(os.path.join(PAQ, carpeta, man)):
            rel_pq = os.path.normpath(os.path.join(base, r['archivo']))
            if (carpeta, rel_pq) in excl:
                ex += 1; continue
            p = os.path.join(raiz, r['archivo'])
            if os.path.exists(p) and os.path.getsize(p) == int(r['bytes']) and sha256_archivo(p) == r['sha256']:
                ok += 1
            else:
                mal += 1
        chk(f'paquete {carpeta}: manifiesto', mal == 0, f'{ok} íntegros, {ex} excluidos de la publicación, {mal} con fallas')


def protocolos():
    chk('protocolo M2 congelado', sha256_archivo(os.path.join(M2_DIR, 'PROTOCOLO_M2_CONGELADO.md')) ==
        '3e9e2eb77bba3f24fbe9b5082759264993b2ec56a1f01fdd5fcb100feab1214e')
    d = os.path.join(RAIZ, 'modelos', 'exp2')
    chk('protocolo NBA EXP 2 congelado', sha256_archivo(os.path.join(d, 'PROTOCOLO_EXP2.md')) ==
        open(os.path.join(d, 'PROTOCOLO_EXP2.sha256')).read().split()[0])
    mod = json.load(open(os.path.join(d, 'modelo_exp2_congelado.json')))
    chk('modelo EXP 2: insumos del paquete', mod['fuente_base_sha256'] == sha256_archivo(os.path.join(PAQ, 'nba_exp2_contexto', 'base.csv'))
        and mod['fuente_box_sha256'] == sha256_archivo(os.path.join(PAQ, 'nba_exp2_contexto', 'box.csv')))


def predicciones():
    sys.path.insert(0, os.path.join(M2_DIR, 'm2_nba'))
    import registro as reg_m2
    ruta = os.path.join(RAIZ, 'registros', 'm2', 'predicciones_m2.csv')
    chk('registro M2: cadena (registro.py congelado)', reg_m2.verificar(ruta)[0])
    pil = leer(os.path.join(M2_DIR, 'registro', 'predicciones_m2.csv')); act = leer(ruta)
    chk('registro M2: filas del 19/12 intactas al inicio de la cadena', act[:len(pil)] == pil, f'{len(pil)} piloto, {len(act)} total')
    sys.path.insert(0, os.path.join(RAIZ, 'modelos', 'exp2')); sys.path.insert(0, os.path.join(RAIZ, 'modelos', 'v13'))
    import correr_exp2, registrar_v13
    for nombre, filas, ok in [('M2', act, True), ('EXP2', correr_exp2.registro().leer(), correr_exp2.registro().verificar()[0]),
                              ('v1.3', registrar_v13.registro().leer(), registrar_v13.registro().verificar()[0])]:
        ids = [r['id'] for r in filas]
        cols = set(filas[0]) if filas else set()
        tarde = sum(iso(r['corte']) >= iso(r['inicio']) or iso(r['registrado_utc']) >= iso(r['inicio']) for r in filas)
        chk(f'registro {nombre}: cadena, IDs únicos, sin resultados, nada posterior al inicio',
            ok and len(ids) == len(set(ids)) and not ({'resultado', 'jugo', 'valor_real'} & cols) and tarde == 0, f'{len(filas)} filas')
    return {'m2': {r['id'] for r in act}, 'exp2': {r['id'] for r in correr_exp2.registro().leer()},
            'v13': {r['id'] for r in registrar_v13.registro().leer()}}


def liquidaciones_y_cortes(ids):
    import liquidar, cortes
    for m in ('m2', 'exp2', 'v13'):
        R = liquidar.reg_liq(m); filas = R.leer()
        huerf = sum(r['id_prediccion'] not in ids[m] for r in filas)
        chk(f'liquidaciones {m}: cadena y referencias', R.verificar()[0] and huerf == 0, f'{len(filas)} filas')
    chk('registro de cortes: cadena', cortes.registro().verificar()[0], f'{len(cortes.registro().leer())} cortes')


def espejo():
    filas = Registro(os.path.join(RAIZ, 'datos', 'espejo_log.csv'), []).leer()
    mal = [r['ruta_copia'] for r in filas if not os.path.exists(os.path.join(RAIZ, r['ruta_copia']))
           or sha256_bytes(leer_copia(os.path.join(RAIZ, r['ruta_copia']))) != r['sha256']]
    prohib = [r['ruta_origen'] for r in filas if r['ruta_origen'].startswith(PROHIBIDOS_PROP_LAB)]
    reg = {os.path.normpath(r['ruta_copia']) for r in filas}
    sueltos = [os.path.relpath(p, RAIZ) for p in glob.glob(os.path.join(RAIZ, 'datos', '**', '*.gz'), recursive=True)
               if os.path.normpath(os.path.relpath(p, RAIZ)) not in reg]
    chk('espejo: copias íntegras', not mal, f'{len(filas)} copias' + (f', fallan {mal[:3]}' if mal else ''))
    chk('espejo: sin salidas derivadas de Prop Lab', not prohib)
    chk('espejo: sin archivos fuera del log', not sueltos, str(sueltos[:3]) if sueltos else '')
    import espejo as esp
    chk('espejo: cadena del log', Registro(esp.LOG, esp.CAMPOS).verificar()[0])


if __name__ == '__main__':
    paquetes(); protocolos(); ids = predicciones(); liquidaciones_y_cortes(ids); espejo()
    print(f'\n{"TODO OK" if not FALLAS else f"{len(FALLAS)} FALLAS"}')
    sys.exit(1 if FALLAS else 0)
