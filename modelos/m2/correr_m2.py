"""Ejecuta M2-exp-1.0 sobre un corte registrado y agrega las filas al registro inmutable de M2.

Uso:  python3 modelos/m2/correr_m2.py <id_corte>   (ver registros/cortes.csv)

- Usa SIN CAMBIOS el código, el protocolo y los datos de entrenamiento del paquete restaurado
  (paquetes/final_v2_2_m2/FINAL/m2): `m2.ajustar(A, día)` con fechas estrictamente anteriores, como `registrar_19-12.py`.
- Continúa la cadena SHA-256 de `registros/m2/predicciones_m2.csv` (copia verificada del registro del 19/12) con el
  `registro.py` congelado: rechaza cortes no anteriores al inicio, filas tardías, IDs repetidos y columnas de resultado.
- Entrada única: precios de Betano del corte. No usa nada derivado de Prop Lab.
"""
import hashlib, json, os, sys, tempfile
RAIZ = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.join(RAIZ, 'herramientas'))
from comun import M2_DIR, Registro, leer_copia, sha256_archivo, iso, CHILE, ahora_utc
sys.path.insert(0, os.path.join(M2_DIR, 'm2_nba'))
import pandas as pd
import m2, registro  # congelados

REG = os.path.join(RAIZ, 'registros', 'm2', 'predicciones_m2.csv')
ENTRENAMIENTO = os.path.join(M2_DIR, 'datos', 'entrenamiento_m2_2026-11-30_a_2026-12-18.csv')
PROTOCOLO_SHA = '3e9e2eb77bba3f24fbe9b5082759264993b2ec56a1f01fdd5fcb100feab1214e'


def corte_por_id(id_corte):
    from cortes import registro as reg_cortes
    for r in reg_cortes().leer():
        if r['id'] == id_corte:
            return r
    raise SystemExit(f'corte {id_corte} no registrado')


def predecir_corte(c):
    """Devuelve (modelo, DataFrame de predicciones M2) para un corte registrado, sin registrar nada."""
    prot = open(os.path.join(M2_DIR, 'PROTOCOLO_M2_CONGELADO.sha256')).read().strip()
    if prot != PROTOCOLO_SHA or sha256_archivo(os.path.join(M2_DIR, 'PROTOCOLO_M2_CONGELADO.md')) != PROTOCOLO_SHA:
        raise SystemExit('el protocolo M2 congelado no coincide con su huella')
    dia = iso(c['generado']).astimezone(CHILE).date().isoformat()
    A = pd.read_csv(ENTRENAMIENTO)
    mod = m2.ajustar(A, dia)
    with tempfile.TemporaryDirectory() as td:
        tmp = os.path.join(td, 'corte.json')
        with open(tmp, 'wb') as f:
            f.write(leer_copia(os.path.join(RAIZ, c['ruta_copia'])))
        L = m2.lineas_de_captura(tmp)
    if L.sha256_fuente.iloc[0] != c['sha256']:
        raise SystemExit('huella del corte distinta de la registrada')
    L['fuente'] = c['ruta_copia']
    return mod, m2.predecir(mod, L)


def filas_registro(mod, P, dia):
    ymd = dia.replace('-', '')
    out = []
    for r in P.itertuples():
        out.append(dict(id=f"M2-{ymd}-{hashlib.sha256(f'{r.partido}|{r.jugador}|{r.mercado}|{r.tipo}|{r.lado}|{r.linea}|{r.corte}'.encode()).hexdigest()[:12]}",
                        version=m2.VERSION, protocolo_sha256=PROTOCOLO_SHA, modelo_fecha_corte=mod['fecha_corte'],
                        fuente=r.fuente, sha256_fuente=r.sha256_fuente, corte=r.corte, inicio=r.inicio, partido=r.partido,
                        jugador=r.jugador, mercado=r.mercado, tipo=r.tipo, lado=r.lado, linea=r.linea, cuota=r.cuota,
                        equilibrio=round(1 / r.cuota, 6), mercado_aj_lado=round(r.mercado_aj_lado, 6),
                        p_m2=round(r.p_m2, 6), dif_m2=round(r.dif_m2, 6)))
    return out


def correr(id_corte):
    c = corte_por_id(id_corte)
    mod, P = predecir_corte(c)
    dia = mod['fecha_corte']
    ac, rech = registro.agregar(REG, filas_registro(mod, P, dia), ahora_utc=ahora_utc())
    ok, msg = registro.verificar(REG)
    return dict(corte=id_corte, dia=dia, lineas=len(P), aceptadas=ac, rechazadas=len(rech),
                motivos=sorted({m for _, m in rech}), cadena=msg, coeficientes=mod['tipos'])


if __name__ == '__main__':
    print(json.dumps(correr(sys.argv[1]), indent=1, ensure_ascii=False, default=str))
