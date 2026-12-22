"""Modelo, reglas, liquidación y protocolos estadísticos congelados (22/12/2026). Falla si cambia una huella.

Para cambiar cualquiera de estos archivos hay que crear una versión nueva autorizada por el usuario y actualizar aquí.
"""
import hashlib
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
HUELLAS = {
    "scripts/motor.py": "16f4411fc2b40dbc9f040c8e0df42802a34b4c80910ccccaa5c226760888c7d1",
    "scripts/precio.py": "7765e579866df0ee0deb036393c6fad242db5d4cc16ab6fe4b996ee4478a9cf6",
    "scripts/reglas.py": "c8111a54c77467aceae0df33052991a47c5a93ca826f277165af97d7cc6ed8b2",
    "scripts/registro.py": "ffba7eb3b38e717bedadd0083c7950dd6c76b22c513a4a0bcfe10bb7c667e2b1",
    "scripts/estados.py": "7fc638b60122c3f4765a90d1921d8ca535324fd15e4dfd77a771eeefaa7e5ba4",
    "scripts/backtest.py": "46abb2f732cb2725c1ae4bcbd68e33c84e426e554fb09db3456c185ad471d766",
    "scripts/reporte_diario.py": "46b9608f3b293bd1b4b90771953caa74f1a4b48e3c23e740adc1eedfa162154c",
    "REGLAS_PROP_LAB.md": "d60122e74260ea59475c7df272dc7922a3242ad7f63f95fb31a5d33947c8d1f5"
}


def cambios(raiz=ROOT):
    return [f for f, h in HUELLAS.items() if hashlib.sha256(open(os.path.join(raiz, f), "rb").read()).hexdigest() != h]


if __name__ == "__main__":
    c = cambios()
    print("Archivos congelados intactos." if not c else f"::error::Archivos congelados modificados: {', '.join(c)}")
    sys.exit(1 if c else 0)
