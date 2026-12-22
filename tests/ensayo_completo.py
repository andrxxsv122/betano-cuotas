"""Ensayo de la corrida diaria completa SIN red ni gasto, sobre una copia desechable.

Ejecuta los pasos reales de .github/workflows/prop_lab.yml (leídos del archivo) con la captura guardada del 20/12 movida
a un horario futuro. APIs simuladas a nivel de urllib. Uso: python tests/ensayo_completo.py [normal|sin_odds|sin_apify] [herramientas NBA EXP]
"""
import csv, json, os, re, shutil, subprocess, sys, tempfile
import yaml

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
esc = sys.argv[1] if len(sys.argv) > 1 else "normal"
D = tempfile.mkdtemp(); W, B = D + "/w", D + "/b.git"
sh = lambda *a, **k: subprocess.run(a, check=True, capture_output=True, text=True, **k).stdout  # noqa: E731
sh("git", "init", "-q", "--bare", "-b", "prop-lab", B); os.makedirs(W)
subprocess.run(f"git -C {ROOT} archive HEAD scripts config.json REGLAS_PROP_LAB.md .github data/registro data/estadisticas data/lesiones data/backtest data/2026-12-20 data/referencia/2026-12-20 data/referencia/ultimo_nba_props.json data/ultimo_nba.json data/motor/ultimo.json | tar x -C {W}", shell=True, check=True)
shutil.copytree(ROOT + "/scripts", W + "/scripts", dirs_exist_ok=True, ignore=shutil.ignore_patterns("__pycache__"))
g = lambda *a: sh("git", *a, cwd=W)  # noqa: E731
g("init", "-q", "-b", "prop-lab"); g("config", "user.name", "e"); g("config", "user.email", "e@users.noreply.github.com")
open(W + "/.gitignore", "w").write("__pycache__/\n"); g("add", "-A"); g("commit", "-q", "-m", "base"); g("remote", "add", "origin", B); g("push", "-q", "origin", "prop-lab")
antes = list(csv.DictReader(open(W + "/data/registro/props.csv")))
os.makedirs(D + "/mock")
open(D + "/mock/sitecustomize.py", "w").write(f'''
import io, json, re, urllib.request, urllib.error, datetime as DT, os
ESC = {esc!r}; W = {W!r}; UTC = DT.timezone.utc
FUT = (DT.datetime.now(UTC) + DT.timedelta(hours=2)).replace(microsecond=0, second=0)
Z = lambda d: d.strftime("%Y-%m-%dT%H:%M:%S.000Z")
def log(x): open({D + "/llamadas.txt"!r}, "a").write(x + "\\n")
class R(io.BytesIO):
    status = 200; headers = {{}}
def err(u, c, t): return urllib.error.HTTPError(u, c, t, {{}}, io.BytesIO(t.encode()))
def abrir(q, timeout=0, **k):
    u = q if isinstance(q, str) else q.full_url
    bet = json.load(open(W + "/data/2026-12-20/1900_nba_completo.json"))["partidos"]
    if "espn" in u:
        f = re.search(r"dates=(\\d+)", u)
        if "scoreboard" in u and f and f.group(1) == FUT.astimezone(DT.timezone(DT.timedelta(hours=-5))).strftime("%Y%m%d"):
            ev = [{{"id": str(9000 + i), "date": Z(FUT), "shortName": e["name"], "season": {{"type": 2}}, "status": {{"type": {{"name": "STATUS_SCHEDULED", "completed": False}}}},
                   "competitions": [{{"competitors": [{{"homeAway": "home", "team": {{"displayName": e["homeTeam"]}}}}, {{"homeAway": "away", "team": {{"displayName": e["awayTeam"]}}}}]}}]}} for i, e in enumerate(bet)]
            return R(json.dumps({{"events": ev}}).encode())
        return R(b'{{"events": []}}')
    if "users/me/limits" in u:
        return R(json.dumps({{"data": {{"current": {{"monthlyUsageUsd": 5.0 if ESC == "sin_apify" else 1.19}}, "limits": {{"maxMonthlyUsageUsd": 5}}, "monthlyUsageCycle": {{"endAt": "2027-01-17T00:00:00Z"}}}}}}).encode())
    if "apify" in u:
        inp = json.loads(q.data); log(f"apify maxEvents={{inp['maxEvents']}}")
        return R(json.dumps([{{**e, "startTime": Z(FUT), "isLive": False}} for e in bet][:inp["maxEvents"]]).encode())
    if "the-odds-api" in u:
        ref = json.load(open(W + "/data/referencia/2026-12-20/1900_nba_props.json"))["partidos"]
        if "/odds" in u:
            log("odds " + str(u.split("markets=")[1].split("&")[0].count(",") + 1))
            r = R(json.dumps([{{**p, "commence_time": Z(FUT)}} for p in ref if p["id"] in u][0]).encode())
        else: r = R(json.dumps([{{k: (Z(FUT) if k == "commence_time" else p[k]) for k in ("id", "home_team", "away_team", "commence_time")}} for p in ref]).encode())
        r.headers = {{"x-requests-remaining": "12" if ESC == "sin_odds" else "316", "x-requests-used": "1", "x-requests-last": "9"}}
        return r
    raise urllib.error.URLError("host no simulado")
urllib.request.urlopen = abrir
''')
wf = yaml.safe_load(open(ROOT + "/.github/workflows/prop_lab.yml"))["jobs"]["prop-lab"]
genv, out, res = {}, {}, {}
def cond(e):
    e = re.sub(r"\$\{\{|\}\}", "", str(e))
    e = re.sub(r"steps\.(\w+)\.outputs\.(\w+)", lambda m: repr(out.get(m[1], {}).get(m[2], "")), e)
    e = re.sub(r"steps\.(\w+)\.outcome", lambda m: repr(res.get(m[1], "skipped")), e)
    e = re.sub(r"inputs\.horas", "''", e); e = re.sub(r"inputs\.\w+", "''", e); e = re.sub(r"secrets\.\w+", "'clave'", e)
    return eval(e.replace("always()", "True").replace("&&", " and ").replace("||", " or ").strip())
ex = lambda v: re.sub(r"\$\{\{(.*?)\}\}", lambda m: str(cond(m[1]) or ""), str(v))  # noqa: E731
rojo = False
for s in wf["steps"]:
    if "run" not in s: continue
    if not cond(s.get("if", "True")) or (rojo and "always()" not in str(s.get("if"))):
        res[s.get("id", "")] = "skipped"; continue
    fo, fe = D + "/o", D + "/e"; open(fo, "w").close(); open(fe, "w").close()
    env = {**os.environ, "PYTHONPATH": D + "/mock", "PYTHONDONTWRITEBYTECODE": "1", "GITHUB_OUTPUT": fo, "GITHUB_ENV": fe, "EVENTO": "schedule", "RUN_ID": "1", "GITHUB_STEP_SUMMARY": "", **genv, **{k: ex(v) for k, v in (s.get("env") or {}).items()}}
    r = subprocess.run(["bash", "-e", "-c", re.sub(r"sleep \d+", "sleep 0", ex(s["run"])).replace("python ", "python3 ")], cwd=W, env=env, capture_output=True, text=True)
    out[s.get("id", "")] = dict(x.split("=", 1) for x in open(fo).read().splitlines()); genv.update(x.split("=", 1) for x in open(fe).read().splitlines())
    res[s.get("id", "")] = "success" if r.returncode == 0 else "failure"
    if r.returncode and not s.get("continue-on-error"): rojo = True
    print(f"[{'ok' if r.returncode == 0 else 'FALLA'}] {s['name'][:70]}")
    print("     " + "\n     ".join((r.stdout + (r.stderr if r.returncode else "")).strip().splitlines()[-4:]))
fin = list(csv.DictReader(open(W + "/data/registro/props.csv")))
print("\nEscenario:", esc, "· job", "ROJO" if rojo else "VERDE", "· filas nuevas", len(fin) - len(antes), "· con referencia", sum(1 for r in fin[len(antes):] if r["prob_justa"]))
P = [c for c in antes[0] if c not in ("estado", "motivo_estado", "resultado", "valor_real", "ganancia", "liquidado_en", "version_liquidacion")]
print("Predicciones antiguas intactas:", all(all(a[c] == b[c] for c in P) for a, b in zip(antes, fin)))
print("Consumo:", sorted(open(D + "/llamadas.txt").read().split("\n")) if os.path.exists(D + "/llamadas.txt") else "ninguno")
print("Marca:", open(W + "/data/registro/corridas_diarias.csv").read().splitlines()[-1])
if len(sys.argv) > 2:  # contrato con NBA EXP, usando sus propias funciones (solo lectura)
    sys.path.insert(0, sys.argv[2]); import datetime, tarea_corte_comun as TC
    hoy = datetime.datetime.now(TC.CHILE).date().isoformat()
    g("fetch", "-q", "origin", "+refs/heads/prop-lab:refs/remotes/origin/prop-lab")
    m = TC.marca_de_hoy(W, "origin/prop-lab", hoy); f, e = TC.foto_diaria(W, "origin/prop-lab", hoy)
    print("NBA EXP lee: marca", m["estado"], "· partidos marca", m["partidos_betano"], "· foto", (f["ruta"], len(f["datos"]["partidos"])) if f else e, "· eventos API", TC.eventos_api(W, "origin/prop-lab"))
shutil.rmtree(D)
