"""Registro inmutable de predicciones M2 (solo agregar). Cada fila guarda el hash de la anterior (cadena SHA-256).
Rechaza: predicciones con corte >= inicio, registradas después del inicio, IDs repetidos o columnas de resultado."""
import csv, hashlib, os, json, datetime as dt
CAMPOS=['id','registrado_utc','version','protocolo_sha256','modelo_fecha_corte','fuente','sha256_fuente','corte','inicio','partido','jugador','mercado','tipo','lado','linea','cuota','equilibrio','mercado_aj_lado','p_m2','dif_m2','hash_anterior','hash_fila']
PROHIBIDAS={'resultado','jugo','valor_real','pts','reb','ast'}
def _h(s): return hashlib.sha256(s.encode()).hexdigest()
def _iso(x): return dt.datetime.fromisoformat(str(x).replace('Z','+00:00'))
def leer(ruta):
    if not os.path.exists(ruta): return []
    return list(csv.DictReader(open(ruta,newline='',encoding='utf-8')))
def verificar(ruta):
    prev='GENESIS'
    for i,r in enumerate(leer(ruta)):
        if r['hash_anterior']!=prev: return False,f'fila {i}: cadena rota'
        cuerpo='|'.join(r[c] for c in CAMPOS if c!='hash_fila')
        if _h(cuerpo)!=r['hash_fila']: return False,f'fila {i}: contenido alterado'
        prev=r['hash_fila']
    return True,'ok'
def agregar(ruta, filas, ahora_utc=None):
    ok,msg=verificar(ruta)
    if not ok: raise RuntimeError('registro inválido: '+msg)
    ahora=ahora_utc or dt.datetime.now(dt.timezone.utc)
    previas=leer(ruta); ids={r['id'] for r in previas}; prev=previas[-1]['hash_fila'] if previas else 'GENESIS'
    nuevo=not os.path.exists(ruta); acept=0; rech=[]
    with open(ruta,'a',newline='',encoding='utf-8') as f:
        w=csv.DictWriter(f,fieldnames=CAMPOS)
        if nuevo: w.writeheader()
        for r in filas:
            if PROHIBIDAS & set(r): raise ValueError('una predicción no puede llevar columnas de resultado')
            if _iso(r['corte'])>=_iso(r['inicio']): rech.append((r['id'],'corte no anterior al inicio')); continue
            if ahora>=_iso(r['inicio']): rech.append((r['id'],'registrada después del inicio')); continue
            if r['id'] in ids: rech.append((r['id'],'ID repetido')); continue
            row={c:str(r.get(c,'')) for c in CAMPOS}; row['registrado_utc']=ahora.isoformat(); row['hash_anterior']=prev
            row['hash_fila']=_h('|'.join(row[c] for c in CAMPOS if c!='hash_fila')); w.writerow(row); prev=row['hash_fila']; ids.add(r['id']); acept+=1
    return acept,rech
