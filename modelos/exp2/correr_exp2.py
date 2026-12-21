"""Ejecuta NBA EXP 2 (piloto experimental) sobre un corte registrado y agrega sus predicciones a su propio registro.

Uso:  python3 modelos/exp2/correr_exp2.py <id_corte> [instantanea_box.csv.gz]

- Necesita la p de M2 del mismo corte (la calcula con el código congelado de M2, sin registrar nada de M2 aquí).
- Box scores: la instantánea más reciente de `datos/prop_lab/estadisticas/jugadores_partidos/` copiada ANTES del
  corte (o la indicada), y solo partidos con fecha anterior al día. Nunca usa salidas de Prop Lab.
- Registro propio: `registros/exp2/predicciones_exp2.csv` (solo agregar, cadena SHA-256, antes del inicio).
- Exclusivamente experimental: no produce recomendaciones.
"""
import hashlib, io, json, os, sys
AQUI = os.path.dirname(os.path.abspath(__file__))
RAIZ = os.path.dirname(os.path.dirname(AQUI))
sys.path.insert(0, os.path.join(RAIZ, 'herramientas')); sys.path.insert(0, AQUI); sys.path.insert(0, os.path.join(RAIZ, 'modelos', 'm2'))
import pandas as pd
from comun import Registro, leer_copia, sha256_archivo, validar_antes_del_inicio, iso, ahora_utc
import exp2, correr_m2

CAMPOS = ['id', 'registrado_utc', 'version', 'protocolo_sha256', 'codigo_sha256', 'modelo_sha256', 'm2_version',
          'id_corte', 'fuente', 'sha256_fuente', 'box_fuente', 'box_sha256', 'corte', 'inicio', 'partido', 'jugador',
          'jugador_id', 'mercado', 'tipo', 'lado', 'linea', 'umbral', 'cuota', 'equilibrio', 'p_m2', 'rol',
          'cerca_codigo', 'cercania', 'p_exp2', 'dif_exp2']
REG = os.path.join(RAIZ, 'registros', 'exp2', 'predicciones_exp2.csv')
PROHIBIDAS = {'resultado', 'jugo', 'valor_real', 'y'}


def registro():
    return Registro(REG, CAMPOS, prohibidas=PROHIBIDAS)


def huellas():
    return dict(protocolo_sha256=sha256_archivo(os.path.join(AQUI, 'PROTOCOLO_EXP2.md')),
                codigo_sha256=sha256_archivo(os.path.join(AQUI, 'exp2.py')),
                modelo_sha256=sha256_archivo(os.path.join(AQUI, 'modelo_exp2_congelado.json')))


def box_antes_de(limite):
    """Instantánea de box scores más reciente publicada antes de `limite` (primer inicio del corte).
    Además, exp2 solo usa partidos con fecha anterior al día, así que nunca entra un resultado del día."""
    log = Registro(os.path.join(RAIZ, 'datos', 'espejo_log.csv'), []).leer()
    c = [r for r in log if r['ruta_origen'] == 'data/estadisticas/jugadores_partidos.csv'
         and iso(r['commit_fecha']) < iso(limite)]
    if not c:
        raise SystemExit('no hay instantánea de box scores anterior al primer inicio del corte')
    return max(c, key=lambda r: iso(r['commit_fecha']))['ruta_copia']


def correr(id_corte, box_copia=None):
    h = huellas()
    esperado = open(os.path.join(AQUI, 'PROTOCOLO_EXP2.sha256')).read().split()[0]
    if h['protocolo_sha256'] != esperado:
        raise SystemExit('PROTOCOLO_EXP2.md no coincide con su huella congelada')
    c = correr_m2.corte_por_id(id_corte)
    mod_m2, P = correr_m2.predecir_corte(c)
    dia = mod_m2['fecha_corte']
    if not box_copia:
        futuros = [x for x in P.inicio.map(iso) if x > ahora_utc()]
        box_copia = box_antes_de(min(futuros).isoformat() if futuros else c['generado'])
    b = pd.read_csv(io.BytesIO(leer_copia(os.path.join(RAIZ, box_copia))))
    Q, excl = exp2.predecir(exp2.cargar_modelo(), P, b, dia)
    ymd = dia.replace('-', ''); box_sha = hashlib.sha256(leer_copia(os.path.join(RAIZ, box_copia))).hexdigest()
    filas = []
    for r in Q.itertuples():
        filas.append(dict(id=f"EXP2-{ymd}-{hashlib.sha256(f'{r.partido}|{r.jugador}|{r.mercado}|{r.tipo}|{r.lado}|{r.linea}|{r.corte}'.encode()).hexdigest()[:12]}",
                          registrado_utc=ahora_utc().isoformat(), version=exp2.VERSION, m2_version=correr_m2.m2.VERSION,
                          id_corte=id_corte, fuente=c['ruta_copia'], sha256_fuente=r.sha256_fuente, box_fuente=box_copia,
                          box_sha256=box_sha, corte=r.corte, inicio=r.inicio, partido=r.partido, jugador=r.jugador,
                          jugador_id=r.jugador_id, mercado=r.mercado, tipo=r.tipo, lado=r.lado, linea=r.linea,
                          umbral=r.umbral_mas, cuota=r.cuota, equilibrio=repr(1 / r.cuota), p_m2=repr(float(r.p_m2)),
                          rol=repr(float(r.rol)), cerca_codigo=r.cerca_codigo, cercania=r.cercania,
                          p_exp2=repr(float(r.p_exp2)), dif_exp2=repr(float(r.dif_exp2)), **h))
    ac, rech = registro().agregar(filas, validar=validar_antes_del_inicio())
    return dict(corte=id_corte, dia=dia, lineas_m2=len(P), lineas_exp2=len(Q), exclusiones_eventos=excl,
                aceptadas=ac, rechazadas=len(rech), motivos=sorted({m for _, m in rech}), cadena=registro().verificar()[1])


if __name__ == '__main__':
    print(json.dumps(correr(*sys.argv[1:3]), indent=1, ensure_ascii=False, default=str))
