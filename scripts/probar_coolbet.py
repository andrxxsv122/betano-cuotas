"""Prueba de acceso a Coolbet Chile (no toca nada de Betano).

1. Abre la página de NBA de Coolbet Chile directo desde GitHub.
2. Si responde, busca en sus archivos JavaScript las rutas internas de datos.
3. Si no responde o la bloquea, repite por un proxy chileno de Apify (si hay APIFY_TOKEN).
Guarda todo en data/prueba_coolbet/.
"""
import json
import os
import re
import ssl
import urllib.request
import urllib.error
from datetime import datetime, timezone, timedelta

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "data", "prueba_coolbet")
os.makedirs(OUT, exist_ok=True)
CHILE = timezone(timedelta(hours=-3))
UA = ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
      "(KHTML, like Gecko) Chrome/131.0 Safari/537.36")

PAGINAS = [
    "https://www.coolbet.com/cl/deportes/baloncesto/estados-unidos/nba",
    "https://www.coolbet.com/cl/deportes/baloncesto",
    "https://www.coolbet.com/cl/deportes",
]
# Rutas candidatas conocidas de la plataforma de Coolbet (se prueban tal cual)
CANDIDATAS = [
    "https://www.coolbet.com/s/sbgate/sports/fo-menu/?country=CL&language=es&layout=EUROPEAN",
    "https://www.coolbet.com/s/sbgate/sports/fo-category/?categoryId=0&language=es&country=CL",
    "https://www.coolbet.com/s/sb-odds/odds/current/fo-matches/?country=CL&language=es",
]
PATRON = re.compile(r"""["'`](/s/[A-Za-z0-9_\-/]+|https://[a-z0-9.\-]*coolbet[a-z0-9.\-]*/[A-Za-z0-9_\-/]+)""")

log = {"inicio": datetime.now(CHILE).isoformat(), "intentos": []}


def abrir(url, opener, nombre):
    req = urllib.request.Request(url, headers={
        "User-Agent": UA, "Accept-Language": "es-CL,es;q=0.9",
        "Accept": "text/html,application/json,*/*"})
    try:
        with opener.open(req, timeout=40) as r:
            body = r.read()
            info = {"via": nombre, "url": url, "estado": r.status,
                    "url_final": r.geturl(), "bytes": len(body),
                    "tipo": r.headers.get("Content-Type")}
            log["intentos"].append(info)
            return body.decode("utf-8", "replace")
    except urllib.error.HTTPError as e:
        cuerpo = e.read().decode("utf-8", "replace")[:500]
        log["intentos"].append({"via": nombre, "url": url, "estado": e.code, "cuerpo": cuerpo})
    except Exception as e:  # noqa: BLE001
        log["intentos"].append({"via": nombre, "url": url, "error": repr(e)[:300]})
    return None


def explorar(opener, nombre):
    rutas = set()
    html_ok = None
    for p in PAGINAS:
        html = abrir(p, opener, nombre)
        if html:
            html_ok = html
            with open(os.path.join(OUT, f"pagina_{nombre}.html"), "w", encoding="utf-8") as f:
                f.write(html[:300000])
            break
    if html_ok:
        rutas.update(PATRON.findall(html_ok))
        scripts = re.findall(r'<script[^>]+src="([^"]+)"', html_ok)
        for s in scripts[:25]:
            if s.startswith("/"):
                s = "https://www.coolbet.com" + s
            js = abrir(s, opener, nombre + "_js")
            if js:
                rutas.update(PATRON.findall(js))
    for c in CANDIDATAS:
        body = abrir(c, opener, nombre)
        if body:
            fn = re.sub(r"[^a-z0-9]+", "_", c.lower())[-80:]
            with open(os.path.join(OUT, f"cand_{nombre}_{fn}.txt"), "w", encoding="utf-8") as f:
                f.write(body[:200000])
    return html_ok is not None, sorted(rutas)


directo = urllib.request.build_opener(urllib.request.HTTPSHandler(context=ssl.create_default_context()))
ok, rutas = explorar(directo, "directo")
log["directo_ok"] = ok
log["rutas_directo"] = rutas[:400]

token = os.environ.get("APIFY_TOKEN")
if not ok and token:
    try:
        with urllib.request.urlopen(f"https://api.apify.com/v2/users/me?token={token}", timeout=30) as r:
            pw = json.loads(r.read())["data"]["proxy"]["password"]
        proxy = f"http://groups-RESIDENTIAL,country-CL:{pw}@proxy.apify.com:8000"
        op = urllib.request.build_opener(urllib.request.ProxyHandler({"http": proxy, "https": proxy}))
        ok2, rutas2 = explorar(op, "proxy_cl")
        log["proxy_ok"] = ok2
        log["rutas_proxy"] = rutas2[:400]
    except Exception as e:  # noqa: BLE001
        log["proxy_error"] = repr(e)[:300]

log["fin"] = datetime.now(CHILE).isoformat()
with open(os.path.join(OUT, "resultado.json"), "w", encoding="utf-8") as f:
    json.dump(log, f, ensure_ascii=False, indent=2)
print(json.dumps({k: v for k, v in log.items() if not k.startswith("rutas")}, ensure_ascii=False, indent=2)[:4000])
