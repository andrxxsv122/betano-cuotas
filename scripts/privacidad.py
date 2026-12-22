"""Barrera de privacidad (desde el 22/12/2026): impide publicar correos, claves o datos de cuenta en el repositorio público.

  python scripts/privacidad.py preparados   -> revisa lo que está por entrar al commit; saca del commit los archivos
                                              con hallazgos (código 1). Nunca imprime el valor encontrado.
  python scripts/privacidad.py todo         -> revisa todos los archivos versionados (código 1 si hay hallazgos)
"""
import os
import re
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CORREO = re.compile(rb"[A-Za-z0-9._%+-]+@[A-Za-z0-9-]+(?:\.[A-Za-z0-9-]+)*\.[A-Za-z]{2,}")
CORREOS_OK = re.compile(rb"@(users\.noreply\.github\.com|anthropic\.com|example\.(com|org))$", re.I)
PATRONES = [
    ("token de GitHub", re.compile(rb"\b(gh[pousr]_[A-Za-z0-9]{30,}|github_pat_[A-Za-z0-9_]{40,})")),
    ("token de Apify", re.compile(rb"\bapify_api_[A-Za-z0-9]{20,}")),
    ("clave en URL", re.compile(rb"[?&](?:apiKey|api_key|token|access_token)=[A-Za-z0-9_-]{16,}", re.I)),
    ("dato de cuenta", re.compile(rb"\"(?:customerID|keyID|customer_id|email|phone)\"\s*:\s*\"[^\"]+\"")),
]
RUTAS = [re.compile(r"(^|/)uso\.json$"), re.compile(r"(^|/)\.env(\.|$)"), re.compile(r"(^|/)(credentials|secrets?)\.json$")]


def hallazgos(ruta, datos):
    out = [f"ruta reservada" for r in RUTAS if r.search(ruta)]
    out += [n for n, p in PATRONES if p.search(datos)]
    if any(not CORREOS_OK.search(c) for c in CORREO.findall(datos)):
        out.append("correo electrónico")
    return out


def git(*a):
    return subprocess.run(["git", "-C", ROOT, *a], capture_output=True, check=True).stdout


def main():
    modo = sys.argv[1] if len(sys.argv) > 1 else "todo"
    prep = modo == "preparados"
    args = ("diff", "--cached", "--name-only", "--diff-filter=ACMR", "-z") if prep else ("ls-files", "-z")
    malos = []
    for r in [x.decode() for x in git(*args).split(b"\0") if x]:
        try:
            datos = git("show", f":{r}") if prep else open(os.path.join(ROOT, r), "rb").read()
        except (OSError, subprocess.CalledProcessError):
            continue
        h = hallazgos(r, datos)
        if h:
            malos.append(r)
            print(f"::error::Privacidad: {r}: {', '.join(sorted(set(h)))} (valor no mostrado)")
            if prep:
                git("reset", "-q", "--", r)
    print(f"Privacidad ({modo}): {len(malos)} archivos con hallazgos")
    sys.exit(1 if malos else 0)


if __name__ == "__main__":
    main()
