"""Actas oficiales de Euroliga -> CSV compactos en data/euroliga_actas/. Solo lectura de la web pública."""
import csv, json, os, time, urllib.request, urllib.error
OUT = "data/euroliga_actas"; os.makedirs(OUT, exist_ok=True)
B = "https://live.euroleague.net/api/%s?gamecode=%d&seasoncode=%s"
log = []
def get(u):
    for i in range(3):
        try:
            r = urllib.request.Request(u, headers={"User-Agent": "Mozilla/5.0 (uso personal, baja frecuencia)"})
            b = urllib.request.urlopen(r, timeout=30).read()
            return json.loads(b) if b.strip() else None
        except urllib.error.HTTPError as e:
            log.append([u, e.code])
            if e.code in (401, 403, 404): return None
        except Exception as e:
            log.append([u, repr(e)[:120]])
        time.sleep(2 + 3 * i)
from concurrent.futures import ThreadPoolExecutor
S = os.environ.get("LIGAS") or "E2026"
top = 185 if S == "E2026" else 380
P, Q, H = [], [], []
def one(g):
    time.sleep(.2)
    return g, get(B % ("Boxscore", g, S)), get(B % ("Header", g, S)) or {}
with ThreadPoolExecutor(4) as ex: R = list(ex.map(one, range(1, top + 1)))
for g, d, h in R:
    if not d or not d.get("Stats"): continue
    H.append({"season": S, "game": g, "live": d.get("Live"), **{k: v for k, v in h.items() if not isinstance(v, (dict, list))}})
    for part in ("ByQuarter", "EndOfQuarter"):
        for r in d.get(part) or []: Q.append({"season": S, "game": g, "tipo": part, **r})
    for i, t in enumerate(d["Stats"]):
        for r in t.get("PlayersStats") or []: P.append({"season": S, "game": g, "lado": i, "equipo_nombre": t.get("Team"), **r})
        for k in ("tmr", "totr"):
            if t.get(k): P.append({"season": S, "game": g, "lado": i, "equipo_nombre": t.get("Team"), **t[k], "Player": k})
def w(n, rows):
    cols = []
    for r in rows:
        for k in r:
            if k not in cols: cols.append(k)
    with open(f"{OUT}/{S}_{n}.csv", "w", newline="", encoding="utf-8") as f:
        x = csv.DictWriter(f, cols); x.writeheader(); x.writerows(rows)
w("jugadores", P); w("cuartos", Q); w("partidos", H)
json.dump({"jugadores": len(P), "cuartos": len(Q), "partidos": len(H), "errores": log}, open(f"{OUT}/{S}_log.json", "w"), indent=1)
print(len(P), len(Q), len(H), log[:10])
