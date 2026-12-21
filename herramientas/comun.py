"""Utilidades comunes de NBA EXP (rama nba-exp). Sin red, sin credenciales.

- Rutas del repositorio y de los paquetes restaurados (solo lectura).
- Huellas SHA-256, copia comprimida determinista (gzip sin fecha) y lectura de copias.
- Registro genérico de solo agregar con cadena SHA-256 por fila (para cortes, v1.3, NBA EXP 2, liquidaciones).
  M2 NO usa este registro: conserva su `registro.py` congelado del paquete.
"""
import csv, gzip, hashlib, io, json, os, re, unicodedata, datetime as dt

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PAQ = os.path.join(RAIZ, 'paquetes')
M2_DIR = os.path.join(PAQ, 'final_v2_2_m2', 'FINAL', 'm2')          # código y protocolo M2 congelados
AUD_DIR = os.path.join(PAQ, 'auditoria_2026-12-20', 'AUDITORIA_NBA_2026-12-20')
EXP2_PAQ = os.path.join(PAQ, 'nba_exp2_contexto')
CHILE = dt.timezone(dt.timedelta(hours=-3))

# Prefijos de Prop Lab que NUNCA se copian ni se usan (salidas derivadas: predicciones, probabilidades, filtros, registros)
PROHIBIDOS_PROP_LAB = ('data/motor', 'data/registro', 'data/backtest', 'data/debates', 'panel',
                       'data/motor_futbol', 'data/registro_futbol', 'data/backtest_futbol', 'panel_futbol')


def rel(p):
    return os.path.relpath(os.path.abspath(p), RAIZ)


def sha256_bytes(b):
    return hashlib.sha256(b).hexdigest()


def sha256_archivo(p):
    h = hashlib.sha256()
    with open(p, 'rb') as f:
        for blk in iter(lambda: f.read(1 << 20), b''):
            h.update(blk)
    return h.hexdigest()


def guardar_gz(datos, destino):
    """Escribe `datos` (bytes) comprimidos con gzip determinista (mtime=0). Devuelve sha256 del original."""
    os.makedirs(os.path.dirname(destino), exist_ok=True)
    buf = io.BytesIO()
    with gzip.GzipFile(filename='', mode='wb', fileobj=buf, mtime=0, compresslevel=9) as g:
        g.write(datos)
    with open(destino, 'wb') as f:
        f.write(buf.getvalue())
    return sha256_bytes(datos)


def leer_copia(p):
    """Bytes originales de una copia (.gz o sin comprimir)."""
    with open(p, 'rb') as f:
        b = f.read()
    return gzip.decompress(b) if p.endswith('.gz') else b


def ahora_utc():
    """Reloj real. Solo las pruebas pueden simular la hora (NBAEXP_SIMULAR_AHORA), y únicamente en una copia de la
    rama dentro de la carpeta temporal del sistema: así nunca se puede antedatar un registro real."""
    s = os.environ.get('NBAEXP_SIMULAR_AHORA')
    if s:
        import tempfile
        if not os.path.realpath(RAIZ).startswith(os.path.realpath(tempfile.gettempdir()) + os.sep):
            raise RuntimeError('hora simulada prohibida fuera de una copia temporal de prueba')
        return iso(s).astimezone(dt.timezone.utc)
    return dt.datetime.now(dt.timezone.utc)


def iso(x):
    return dt.datetime.fromisoformat(str(x).replace('Z', '+00:00'))


def nm(s):
    """Normalización de nombres (misma idea que sim.py v1.3: sin tildes, sin sufijos)."""
    s = unicodedata.normalize('NFKD', str(s)).encode('ascii', 'ignore').decode().lower()
    s = re.sub(r'[^a-z ]', '', s.replace('-', ' '))
    return ' '.join(w for w in s.split() if w not in ('jr', 'sr', 'ii', 'iii', 'iv'))


# ---------------- registro genérico con cadena SHA-256 ----------------
class Registro:
    """CSV de solo agregar. Cada fila guarda el hash de la anterior y el suyo. Nunca reescribe filas."""

    def __init__(self, ruta, campos, prohibidas=()):
        self.ruta, self.campos, self.prohibidas = ruta, list(campos), set(prohibidas)
        self._todos = self.campos + ['hash_anterior', 'hash_fila']

    def leer(self):
        if not os.path.exists(self.ruta):
            return []
        with open(self.ruta, newline='', encoding='utf-8') as f:
            return list(csv.DictReader(f))

    def _h(self, row):
        return sha256_bytes('|'.join(str(row[c]) for c in self._todos if c != 'hash_fila').encode())

    def verificar(self):
        if os.path.exists(self.ruta):
            with open(self.ruta, newline='', encoding='utf-8') as f:
                cab = next(csv.reader(f), None)
            if cab is not None and cab != self._todos:
                return False, 'encabezado distinto'
        prev = 'GENESIS'
        for i, r in enumerate(self.leer()):
            if r['hash_anterior'] != prev:
                return False, f'fila {i}: cadena rota'
            if self._h(r) != r['hash_fila']:
                return False, f'fila {i}: contenido alterado'
            prev = r['hash_fila']
        return True, 'ok'

    def crear_vacio(self):
        if not os.path.exists(self.ruta):
            os.makedirs(os.path.dirname(self.ruta), exist_ok=True)
            with open(self.ruta, 'w', newline='', encoding='utf-8') as f:
                csv.writer(f).writerow(self._todos)

    def agregar(self, filas, clave='id', validar=None):
        """Agrega filas nuevas. `validar(fila)` devuelve None o el motivo de rechazo. Devuelve (aceptadas, rechazos)."""
        ok, msg = self.verificar()
        if not ok:
            raise RuntimeError(f'registro inválido ({self.ruta}): {msg}')
        self.crear_vacio()
        previas = self.leer()
        ids = {r[clave] for r in previas}
        prev = previas[-1]['hash_fila'] if previas else 'GENESIS'
        acept, rech = 0, []
        with open(self.ruta, 'a', newline='', encoding='utf-8') as f:
            w = csv.DictWriter(f, fieldnames=self._todos)
            for r in filas:
                if self.prohibidas & set(r):
                    raise ValueError(f'columnas prohibidas en {self.ruta}: {self.prohibidas & set(r)}')
                extra = set(r) - set(self.campos)
                if extra:
                    raise ValueError(f'columnas desconocidas: {sorted(extra)}')
                if str(r.get(clave)) in ids:
                    rech.append((r.get(clave), 'ID repetido')); continue
                motivo = validar(r) if validar else None
                if motivo:
                    rech.append((r.get(clave), motivo)); continue
                row = {c: '' if r.get(c) is None else str(r.get(c)) for c in self.campos}
                row['hash_anterior'] = prev
                row['hash_fila'] = self._h(row)
                w.writerow(row); prev = row['hash_fila']; ids.add(row[clave]); acept += 1
        return acept, rech


def validar_antes_del_inicio(ahora=None):
    """Regla anti-reconstrucción: corte < inicio y registro < inicio (reloj real)."""
    ahora = ahora or ahora_utc()

    def v(r):
        if iso(r['corte']) >= iso(r['inicio']):
            return 'corte no anterior al inicio'
        if ahora >= iso(r['inicio']):
            return 'registrada después del inicio'
        return None
    return v


def cargar_json(p):
    return json.loads(leer_copia(p))
