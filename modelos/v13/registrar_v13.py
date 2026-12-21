"""Registro por predicción del motor de PRODUCCIÓN NBA v1.3 (control 2.2), separado de M2 y de NBA EXP 2.

Uso:  python3 modelos/v13/registrar_v13.py <id_corte> <predicciones.csv>

El motor de producción se ejecuta en la sesión de análisis (Análisis Deportivo), con su versión y semilla. Su código
congelado del 20/12 está en paquetes/auditoria_2026-12-20/.../motor_congelado y contiene constantes de ese día
(lesiones, equipos): no se reutilizan para otra fecha. Este script solo REGISTRA lo que esa corrida produjo:
- exige un corte registrado en registros/cortes.csv y la misma huella en cada fila,
- rechaza filas con corte o registro posterior al inicio (no se reconstruye nada después),
- solo agrega, con ID único y cadena SHA-256. Las liquidaciones van en liquidaciones/v13/.

Columnas obligatorias del CSV de entrada: version, codigo_sha256, semilla, iteraciones, partido, inicio, jugador,
mercado, tipo, lado, linea, cuota, p_sim, p_final, p_final_conservadora, estado_control.
Opcionales: lesiones_fuente, lesiones_hora, motivo.
"""
import hashlib, os, sys
RAIZ = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.join(RAIZ, 'herramientas')); sys.path.insert(0, os.path.join(RAIZ, 'modelos', 'm2'))
import pandas as pd
from comun import Registro, validar_antes_del_inicio, ahora_utc

CAMPOS = ['id', 'registrado_utc', 'version', 'codigo_sha256', 'semilla', 'iteraciones', 'id_corte', 'fuente',
          'sha256_fuente', 'lesiones_fuente', 'lesiones_hora', 'corte', 'inicio', 'partido', 'jugador', 'mercado',
          'tipo', 'lado', 'linea', 'cuota', 'equilibrio', 'p_sim', 'p_final', 'p_final_conservadora',
          'ventaja_conservadora', 'estado_control', 'motivo']
OBLIG = ['version', 'codigo_sha256', 'semilla', 'iteraciones', 'partido', 'inicio', 'jugador', 'mercado', 'tipo',
         'lado', 'linea', 'cuota', 'p_sim', 'p_final', 'p_final_conservadora', 'estado_control']
REG = os.path.join(RAIZ, 'registros', 'v13', 'predicciones_v13.csv')


def _t(x):
    return '' if x is None or (isinstance(x, float) and x != x) else x


def registro():
    return Registro(REG, CAMPOS, prohibidas={'resultado', 'jugo', 'valor_real'})


def registrar(id_corte, ruta_csv):
    from correr_m2 import corte_por_id
    c = corte_por_id(id_corte)
    D = pd.read_csv(ruta_csv)
    falta = [x for x in OBLIG if x not in D.columns]
    if falta:
        raise SystemExit(f'faltan columnas: {falta}')
    filas = []
    for r in D.to_dict('records'):
        ymd = str(c['generado'])[:10].replace('-', '')
        clave = f"{r['partido']}|{r['jugador']}|{r['mercado']}|{r['tipo']}|{r['lado']}|{r['linea']}|{c['generado']}|{r['version']}"
        cuota = float(r['cuota'])
        filas.append(dict(id=f'V13-{ymd}-{hashlib.sha256(clave.encode()).hexdigest()[:12]}', registrado_utc=ahora_utc().isoformat(),
                          id_corte=id_corte, fuente=c['ruta_copia'], sha256_fuente=c['sha256'], corte=c['generado'],
                          equilibrio=repr(1 / cuota), ventaja_conservadora=repr(float(r['p_final_conservadora']) - 1 / cuota),
                          lesiones_fuente=_t(r.get('lesiones_fuente')), lesiones_hora=_t(r.get('lesiones_hora')),
                          motivo=_t(r.get('motivo')), **{k: r[k] for k in OBLIG}))
    return registro().agregar(filas, validar=validar_antes_del_inicio())


if __name__ == '__main__':
    ac, rech = registrar(sys.argv[1], sys.argv[2])
    print(f'aceptadas {ac}, rechazadas {len(rech)}', sorted({m for _, m in rech}))
