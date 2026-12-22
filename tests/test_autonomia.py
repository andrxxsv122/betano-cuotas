"""Pruebas sin red de la operación autónoma (22/12/2026)."""
import contextlib
import csv
import io
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from datetime import date, datetime, timedelta, timezone
from unittest import mock

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "scripts"))
import auditor as AU  # noqa: E402
import calendario as CAL  # noqa: E402
import cierre_necesario as CN  # noqa: E402
import congelado  # noqa: E402
import corrida_diaria as CD  # noqa: E402
import despachador as DP  # noqa: E402
import guardia as GU  # noqa: E402
import presupuesto as PRE  # noqa: E402
import privacidad as PV  # noqa: E402


def t(s):
    return datetime.fromisoformat(s).replace(tzinfo=CAL.SCL)


def juego(i, ini, a="Miami Heat", b="Chicago Bulls", **k):
    return {"id": str(i), "inicio": ini, "local": a, "visita": b, "estado": "STATUS_SCHEDULED", "terminado": False, **k}


def pick(ini="2026-12-22T03:00:00.000Z", **k):
    return {"fecha_et": "2026-12-21", "partido": "Miami Heat - Chicago Bulls", "inicio": ini, "jugador": "X", "stat": "reb", "linea": "2.5",
            "lado": "menos", "clase": "limpia", "resultado": "", "cuota_cierre": "", "estado": "", "clv": "", "cuota": "1.9", "puntos": "1",
            "registrado": "2026-12-21T16:46-03:00", **k}


CART = [juego(1, "2026-12-22T00:00:00Z"), juego(2, "2026-12-22T03:00:00Z", "Los Angeles Lakers", "Indiana Pacers")]
OK = [{"fecha": "2026-12-21", "hora": "16:47:00", "estado": "ok", "detalle": ""}]


class Despacho(unittest.TestCase):
    def d(self, hora, marcas=(), diarias=(), filas=(), log=(), inter="activo", cart=CART):
        return DP.decidir(t(hora), list(marcas), list(diarias), cart, list(filas), list(log), inter)

    def test_diaria_a_la_hora_y_una_vez(self):
        self.assertEqual(self.d("2026-12-21T16:44:00")[0], "ninguna")
        self.assertEqual(self.d("2026-12-21T16:45:00")[0], "diaria")
        self.assertEqual(self.d("2026-12-21T16:55:00", diarias=OK)[0], "ninguna")

    def test_disparo_atrasado_recupera(self):
        self.assertEqual(self.d("2026-12-21T22:52:00")[0], "diaria")  # el caso real del 21/12
        tarde = [juego(1, "2026-12-22T00:00:00Z")]
        self.assertEqual(self.d("2026-12-21T22:52:00", cart=tarde)[0], "ninguna")  # todo empezó: no gasta Apify

    def test_reintentos_acotados(self):
        inc = lambda h: {"fecha": "2026-12-21", "hora": h, "estado": "incompleta", "detalle": ""}  # noqa: E731
        self.assertEqual(self.d("2026-12-21T17:00:00", diarias=[inc("16:46:00")])[0], "ninguna")
        self.assertEqual(self.d("2026-12-21T17:07:00", diarias=[inc("16:46:00")])[0], "diaria")
        self.assertEqual(self.d("2026-12-21T18:30:00", diarias=[inc("16:46:00")] * 4)[0], "ninguna")

    def test_cierre_primero_y_un_intento(self):
        self.assertEqual(self.d("2026-12-21T23:35:00", filas=[pick()], diarias=OK)[0], "cierre")
        self.assertEqual(self.d("2026-12-21T23:35:00", filas=[pick()], diarias=OK, inter="pausado")[0], "ninguna")
        log = [{"partido": "Miami Heat - Chicago Bulls", "inicio": "2026-12-22T03:00:00.000Z"}]
        self.assertEqual(self.d("2026-12-21T23:35:00", filas=[pick()], diarias=OK, log=log)[0], "ninguna")

    def test_liquidacion_sin_diaria(self):
        self.assertEqual(self.d("2026-12-22T05:05:00")[:2], ("liquidacion", "05:00"))
        m = [{"fecha": "2026-12-22", "tarea": "liquidacion", "turno": "05:00", "estado": "ok"}]
        self.assertEqual(self.d("2026-12-22T05:25:00", marcas=m)[0], "ninguna")
        self.assertEqual(self.d("2026-12-22T14:00:00", marcas=m)[:2], ("liquidacion", "09:00"))  # turno atrasado
        self.assertEqual(self.d("2026-12-22T05:25:00", marcas=[{**m[0], "estado": "fallo"}] * 3)[0], "ninguna")

    def test_auditor(self):
        self.assertEqual(self.d("2026-12-21T17:45:00", diarias=OK)[2], "17:45")
        self.assertIsNone(self.d("2026-12-21T17:55:00", diarias=OK, marcas=[{"fecha": "2026-12-21", "tarea": "auditor", "turno": "17:45", "estado": "ok"}])[2])


class Cupos(unittest.TestCase):
    def test_reparto_no_supera_el_cupo_en_un_mes(self):
        ps = [juego(100 * d + k, f"2027-01-{d:02d}T23:30:00Z") for d in range(1, 32) for k in range(8)]
        saldo, usados, dias = 500, 0, []
        for d in range(1, 32):
            n = PRE.partidos_con_referencia(saldo, date(2027, 1, d), ps, 8)
            saldo -= 9 * n + n
            dias.append(n)
        self.assertGreaterEqual(saldo, PRE.RESERVA_REF)
        self.assertGreaterEqual(sum(dias), 47)      # usa casi todo el cupo
        self.assertTrue(all(n >= 1 for n in dias))  # todos los días tienen algo de referencia

    def test_sin_saldo(self):
        self.assertEqual(PRE.partidos_con_referencia(None, date(2026, 12, 22), [], 5), 0)
        self.assertEqual(PRE.partidos_con_referencia(28, date(2026, 12, 22), [], 5), 0)

    def test_apify(self):
        ps = [juego(d, f"2026-12-{d}T23:30:00Z") for d in range(22, 32)]
        f = lambda usado, n: PRE.eventos_apify(usado, 5.0, date(2027, 1, 1), date(2026, 12, 22), ps, n, 0.02)  # noqa: E731
        self.assertEqual(f(0.5, 3), 3)
        self.assertEqual(f(0.5, 14), 14)
        self.assertEqual(f(4.695, 5), 0)
        self.assertEqual(f(4.6, 5), 1)

    def test_apify_dura_todo_el_ciclo(self):
        g = [3, 14, 0, 5, 9, 7, 11, 4, 8, 12, 6, 7, 9, 3, 10, 5, 12, 6, 8, 4, 9, 7, 11, 5, 8, 6]  # cartelera variable
        ps = [juego(100 * i + k, f"{date(2026, 12, 22) + timedelta(days=i)}T23:30:00Z") for i, n in enumerate(g) for k in range(n)]
        usado, tot, minimo = 1.19, 0, 99
        for i, n in enumerate(g):
            if n:
                b = PRE.eventos_apify(usado, 5.0, date(2027, 1, 17), date(2026, 12, 22) + timedelta(days=i), ps, n, 0.02)
                usado += (b + 1) * 0.02
                tot += b
                minimo = min(minimo, b)
        self.assertLess(usado, 5.0)
        self.assertGreaterEqual(minimo, 3)
        self.assertGreater(tot, sum(min(n, 5) for n in g))

    def test_sorteo_reproducible(self):
        self.assertEqual(PRE.sorteo("2026-12-22", "A", "B"), PRE.sorteo("2026-12-22", "a", "b"))
        self.assertNotEqual(PRE.sorteo("2026-12-22", "A", "B"), PRE.sorteo("2026-12-23", "A", "B"))

    def test_cierre_pide_solo_mercados_con_seleccion(self):
        o = CN.objetivo([pick(), pick(stat="ast", jugador="Y"), pick(stat="pts", clase="leve")], t("2026-12-21T23:35:00"), 10, 30)
        self.assertEqual(o[0]["mercados"], ["player_assists", "player_rebounds"])
        self.assertEqual([x["creditos"] for x in CN.asignar_referencia(o, 100, 20)], [2])
        x = CN.asignar_referencia(o, 21, 20)[0]
        self.assertEqual((x["con_referencia"], x["creditos"]), (False, 0))  # se cierra igual, sin CLV


class Parcial(unittest.TestCase):
    """Corre referencia_odds_api.py completo en una copia, con la API simulada."""

    def correr(self, saldo, falla=None, cierre=None, otro_dia=False):
        d = tempfile.mkdtemp(); self.addCleanup(shutil.rmtree, d)
        shutil.copytree(os.path.join(ROOT, "scripts"), d + "/scripts", ignore=shutil.ignore_patterns("__pycache__"))
        os.makedirs(d + "/data/operacion")
        ini = (datetime.now(timezone.utc) + timedelta(minutes=25 if cierre else 180)).strftime("%Y-%m-%dT%H:%M:%SZ")
        evs = [{"id": f"e{i}", "home_team": f"Local {i}", "away_team": f"Visita {i}", "commence_time": ini} for i in range(6)]
        hoy = list(evs)
        if otro_dia:  # Local 0 vuelve a jugar en 3 días: no debe gastar cupo hoy
            evs.append({"id": "futuro", "home_team": "Local 0", "away_team": "Visita 9", "commence_time": (datetime.now(timezone.utc) + timedelta(days=3)).strftime("%Y-%m-%dT%H:%M:%SZ")})
        json.dump({"partidos": [{"homeTeam": e["home_team"], "awayTeam": e["away_team"], "startTime": ini.replace("Z", ".000Z")} for e in hoy]}, open(d + "/data/ultimo_nba.json", "w"))
        dia = CAL.jornada(ini)
        json.dump({"partidos": [juego(i, ini) for i in range(6)]}, open(d + "/data/operacion/calendario.json", "w"))
        env = {**os.environ, "ODDS_API_KEY": "clave-secreta-123", "PRESUPUESTO": "" if cierre else "1", "ALTERNAS": "1", "MAX_PARTIDOS": "15", "CIERRE": "1" if cierre else "0"}
        if cierre:
            json.dump({"partidos": [{"partido": "Local 2 - Visita 2", "inicio": ini, "mercados": ["player_rebounds"], "con_referencia": True}]}, open(d + "/obj.json", "w"))
            env["CIERRE_OBJETIVO"] = d + "/obj.json"
        guion = f'''
import io, json, runpy, sys, urllib.request, urllib.error
E = json.loads({json.dumps(json.dumps(evs))}); S = [{saldo}]; F = {falla!r}
class R(io.BytesIO):
    headers = {{}}
def abrir(u, timeout=0):
    u = u if isinstance(u, str) else u.full_url
    print("LLAMADA", u.split("?")[0].split("/v4/")[1], u.split("markets=")[1].split("&")[0].count(",") + 1 if "markets=" in u else 0)
    if F == "red": raise urllib.error.URLError("sin red")
    if "/odds" in u:
        if F == "cupo": raise urllib.error.HTTPError(u, 401, "x", {{}}, io.BytesIO(b"OUT_OF_USAGE_CREDITS"))
        S[0] -= u.split("markets=")[1].split("&")[0].count(",") + 1
        r = R(json.dumps({{**[e for e in E if e["id"] in u][0], "bookmakers": [{{"key": "fanduel", "markets": []}}]}}).encode())
    else: r = R(json.dumps(E).encode())
    r.headers = {{"x-requests-remaining": str(S[0]), "x-requests-used": "1", "x-requests-last": "9"}}
    return r
urllib.request.urlopen = abrir
sys.argv = ["x"]; sys.path.insert(0, {d + "/scripts"!r})
runpy.run_path({d + "/scripts/referencia_odds_api.py"!r}, run_name="__main__")
'''
        r = subprocess.run([sys.executable, "-B", "-c", guion], capture_output=True, text=True, env=env)
        self.assertNotIn("clave-secreta", r.stdout + r.stderr)
        self.assertEqual(r.returncode, 0, r.stderr)
        return r.stdout, json.load(open(d + "/data/referencia/ultimo_nba_props.json")), dia

    def test_reparte_y_mantiene_9_mercados(self):
        out, j, dia = self.correr(120)
        n = PRE.partidos_con_referencia(120, date.fromisoformat(datetime.now(CAL.SCL).date().isoformat()), [juego(1, dia + "T23:00:00Z")], 6)
        self.assertEqual(len(j["partidos"]), n)
        self.assertEqual(out.count("/odds 9"), n)
        self.assertEqual(len(j["seleccion"]["sin_pedir_por_cupo"]), 6 - n)
        self.assertEqual(j["eventos_api_12h"], 6)  # lo lee NBA EXP

    def test_no_paga_partidos_de_otro_dia(self):
        out, j, _ = self.correr(5000, otro_dia=True)
        self.assertEqual(j["seleccion"]["elegibles"], 6)
        self.assertNotIn("futuro", out)

    def test_sin_cupo_o_sin_red_no_deja_referencia_vieja(self):
        for falla in ("cupo", "red"):
            _, j, _ = self.correr(300, falla)
            self.assertEqual(j["partidos"], [])
            self.assertEqual(j["descargado"][:10], datetime.now(CAL.SCL).date().isoformat())
        self.assertIsNone(j["eventos_api_12h"])

    def test_cierre_un_credito(self):
        out, j, _ = self.correr(100, cierre=True)
        self.assertEqual(out.count("/odds 1"), 1)
        self.assertEqual(len(j["partidos"]), 1)


class Cobertura(unittest.TestCase):
    BET = {"generado": "2026-12-21T22:53:00-03:00", "partidos": [{"homeTeam": "Los Angeles Lakers", "awayTeam": "Indiana Pacers"}]}

    def test_no_esconde_la_perdida(self):
        c = CD.evaluar_cobertura("2026-12-21", t("2026-12-21T22:53:00"), CART, self.BET,
                                 [pick(partido="Los Angeles Lakers - Indiana Pacers", registrado="2026-12-21T22:53-03:00")], {"partidos": []})
        self.assertEqual((c["calidad"], c["cartelera"], c["registrados"], c["empezados_antes"]), ("parcial_tardia", 2, 1, 1))
        self.assertIn("Chicago Bulls @ Miami Heat", c["sin_captura"])

    def test_clippers(self):
        c = CD.evaluar_cobertura("2026-12-21", t("2026-12-21T16:47:00"), [juego(1, "2026-12-22T03:30:00Z", "LA Clippers", "Denver Nuggets")],
                                 self.BET, [pick(partido="Los Angeles Clippers - Denver Nuggets")], {})
        self.assertEqual(c["calidad"], "completa")

    def test_contrato_nba_exp(self):
        """NBA EXP lee fecha, estado (ok|sin_partidos), hora, detalle y partidos_betano por nombre de columna."""
        self.assertEqual(CD.COMPLETAS, ("ok", "sin_partidos"))
        for c in ("fecha", "hora", "estado", "partidos_betano", "detalle", "eventos_odds_api_12h"):
            self.assertIn(c, CD.COLS)
        with open(CD.MARCA, encoding="utf-8") as f:
            self.assertEqual(next(csv.reader(f)), CD.COLS)


class Auditoria(unittest.TestCase):
    def rev(self, hora, diarias, cob=(), filas=(), saldo=300):
        return AU.revisar(t(hora), list(diarias), [], list(cob), list(filas), [], CART, saldo, {"usado": 1, "limite": 5, "fin": "2027-01-05"}, {"cloudflare": 0, "github": 4})[1]

    def test_detecta(self):
        cod = lambda h, n: {c for x, c, _ in h if x == n}  # noqa: E731
        self.assertIn("diaria", cod(self.rev("2026-12-21T17:45:00", []), "error"))
        self.assertNotIn("diaria", cod(self.rev("2026-12-21T17:45:00", OK), "error"))
        self.assertIn("reloj_cloudflare", cod(self.rev("2026-12-21T17:45:00", OK), "aviso"))
        c = {"fecha": "2026-12-21", "calidad": "parcial_tardia", "registrados": 2, "cartelera": 10, "con_referencia": 2, "empezados_antes": 8, "sin_captura": "A"}
        h = self.rev("2026-12-22T09:30:00", OK, [c], [pick(inicio="2026-12-21T20:00:00Z")])
        self.assertTrue({"cobertura", "cierres"} <= cod(h, "aviso"))
        self.assertIn("liquidacion", cod(h, "error"))
        self.assertIn("odds_api", cod(self.rev("2026-12-21T17:45:00", OK, saldo=5), "aviso"))
        self.assertIn("duplicados", cod(self.rev("2026-12-21T17:45:00", OK, filas=[pick(), pick()]), "error"))


class Varios(unittest.TestCase):
    def test_congelado(self):
        self.assertEqual(congelado.cambios(), [])

    def test_guardia(self):
        ah = datetime(2026, 12, 22, 1, 56, tzinfo=timezone.utc)
        g = GU.agenda([pick(), pick(jugador="Z"), pick(inicio="2026-12-22T03:30:00Z", clase="leve")], [], ah)
        self.assertEqual([x.isoformat() for x in g], ["2026-12-22T02:38:00+00:00"])
        self.assertEqual(GU.agenda([pick()], [{"partido": "Miami Heat - Chicago Bulls", "inicio": "2026-12-22T03:00:00.000Z"}], ah), [])

    def test_privacidad(self):
        self.assertTrue(PV.hallazgos("data/x.json", b'{"a": "persona@' + b'correo.cl"}'))
        self.assertTrue(PV.hallazgos("data/referencia_sgo/uso.json", b"{}"))
        self.assertTrue(PV.hallazgos("x", b'"customer' + b'ID": "abc"'))
        self.assertTrue(PV.hallazgos("x", b"https://a.b/c?api" + b"Key=0123456789abcdef0123"))
        self.assertEqual(PV.hallazgos("x", b"cuotas-bot@users.noreply.github.com y uses: actions/checkout@v4"), [])

    def test_barrera_en_el_commit(self):
        d = tempfile.mkdtemp(); self.addCleanup(shutil.rmtree, d)
        g = lambda *a, c=d: subprocess.run(["git", *a], cwd=c, capture_output=True, text=True)  # noqa: E731
        g("init", "--bare", "-q", "-b", "prop-lab", "r.git"); g("clone", "-q", "r.git", "w"); w = d + "/w"
        shutil.copytree(os.path.join(ROOT, "scripts"), w + "/scripts", ignore=shutil.ignore_patterns("__pycache__"))
        os.makedirs(w + "/data")
        g("checkout", "-q", "-b", "prop-lab", c=w); g("add", ".", c=w)
        g("-c", "user.name=a", "-c", "user.email=a@users.noreply.github.com", "commit", "-q", "-m", "x", c=w); g("push", "-q", "origin", "prop-lab", c=w)
        open(w + "/data/bueno.csv", "w").write("a\n1\n"); open(w + "/data/malo.json", "w").write('{"ema' + 'il": "persona@' + 'correo.cl"}')
        r = subprocess.run(["bash", "scripts/guardar.sh", "prueba", "data"], cwd=w, capture_output=True, text=True)
        self.assertEqual(r.returncode, 1, r.stdout + r.stderr)
        self.assertNotIn("persona", r.stdout + r.stderr)
        arch = g("--git-dir=r.git", "ls-tree", "-r", "--name-only", "prop-lab").stdout
        self.assertIn("data/bueno.csv", arch); self.assertNotIn("malo", arch)

    def test_dos_procesos_anotan_a_la_vez(self):
        """22/12, 12:51: la liquidación y el auditor agregaron una fila a tareas.csv a la vez y el auditor no pudo guardar."""
        for previo in ("", "fecha,tarea\n2026-12-21,x\n"):
            d = tempfile.mkdtemp(); self.addCleanup(shutil.rmtree, d)
            g = lambda *a, c=d: subprocess.run(["git", *a], cwd=c, capture_output=True, text=True)  # noqa: E731
            g("init", "--bare", "-q", "-b", "prop-lab", "r.git"); g("clone", "-q", "r.git", "w"); w = d + "/w"
            shutil.copytree(os.path.join(ROOT, "scripts"), w + "/scripts", ignore=shutil.ignore_patterns("__pycache__"))
            shutil.copy(os.path.join(ROOT, ".gitattributes"), w); os.makedirs(w + "/data/operacion")
            if previo:
                open(w + "/data/operacion/tareas.csv", "w").write(previo)
            g("checkout", "-q", "-b", "prop-lab", c=w); g("add", ".", c=w)
            g("-c", "user.name=a", "-c", "user.email=a@users.noreply.github.com", "commit", "-q", "-m", "x", c=w); g("push", "-q", "origin", "prop-lab", c=w)
            g("clone", "-q", "r.git", "w2")
            for c, fila in ((w, "2026-12-22,liquidacion"), (d + "/w2", "2026-12-22,auditor")):
                a = c + "/data/operacion/tareas.csv"; os.makedirs(os.path.dirname(a), exist_ok=True)
                with open(a, "a") as f:
                    f.write(("" if previo else "fecha,tarea\n") + fila + "\n")
                r = subprocess.run(["bash", "scripts/guardar.sh", "prueba", "data"], cwd=c, capture_output=True, text=True)
                self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
            final = g("--git-dir=r.git", "show", "prop-lab:data/operacion/tareas.csv").stdout.splitlines()
            self.assertEqual(sorted(final), sorted((previo or "fecha,tarea\n").splitlines() + ["2026-12-22,liquidacion", "2026-12-22,auditor"]))
            self.assertEqual(final[0], "fecha,tarea")

    def test_reutiliza_lo_pagado(self):
        with tempfile.NamedTemporaryFile("w", suffix=".json", delete=False) as f:
            json.dump({"generado": "2026-12-21T16:46:00-03:00", "partidos": [{}]}, f)
        self.assertTrue(CD._reutilizable(f.name, "generado", t("2026-12-21T17:07:00")))
        self.assertFalse(CD._reutilizable(f.name, "generado", t("2026-12-21T18:07:00")))
        os.unlink(f.name)


if __name__ == "__main__":
    unittest.main()
