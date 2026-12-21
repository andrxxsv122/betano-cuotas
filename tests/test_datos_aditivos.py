"""Pruebas sin red de las mejoras aditivas del 21/12/2026: historial de lesiones, tiros y faltas de ESPN en archivo
aparte (con relleno idempotente) y cobertura de props por partido. ESPN se simula; nada sale a la red."""
import csv
import io
import json
import os
import runpy
import shutil
import sys
import tempfile
import unittest
from unittest import mock

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "scripts"))
import cobertura_props as COB  # noqa: E402

NOMBRES = ["MIN", "FG", "3PT", "FT", "OREB", "DREB", "REB", "AST", "STL", "BLK", "TO", "PF", "+/-", "PTS"]


def summary(ev_id):
    def eq(abbr, base):
        return {"team": {"abbreviation": abbr}, "statistics": [{"names": NOMBRES, "athletes": [
            {"athlete": {"id": f"{base}1", "displayName": f"Jugador {abbr} 1"}, "starter": True,
             "stats": ["34", "9-17", "3-8", "4-5", "1", "5", "6", "7", "2", "0", "3", "4", "+6", "25"]},
            {"athlete": {"id": f"{base}2", "displayName": f"Jugador {abbr} 2"}, "didNotPlay": True, "stats": []},
        ]}]}
    return {"boxscore": {"players": [eq("AAA", "1"), eq("BBB", "2")]},
            "header": {"competitions": [{"competitors": [{"team": {"abbreviation": "AAA"}, "homeAway": "home"},
                                                         {"team": {"abbreviation": "BBB"}, "homeAway": "away"}]}]},
            "injuries": [{"team": {"abbreviation": "AAA"}, "injuries": [
                {"athlete": {"displayName": "Lesionado AAA"}, "status": "Out", "details": {"type": "Knee"}}]}]}


class FalsaRespuesta(io.BytesIO):
    def __enter__(self):
        return self

    def __exit__(self, *a):
        return False


def falso_urlopen(req, timeout=None):
    url = req.full_url if hasattr(req, "full_url") else req
    if "scoreboard" in url:
        evs = []
        if "dates=20261220" in url:
            evs = [{"id": "999001", "status": {"type": {"completed": True}}, "season": {"type": 2}, "shortName": "AAA @ BBB"}]
        if "dates=20261221" in url:  # para lesiones: partido de hoy sin terminar
            evs = [{"id": "999002", "status": {"type": {"completed": False}}, "shortName": "AAA @ BBB"}]
        return FalsaRespuesta(json.dumps({"events": evs}).encode())
    if "summary?event=" in url:
        return FalsaRespuesta(json.dumps(summary(url.split("=")[-1])).encode())
    raise AssertionError(f"URL inesperada: {url}")


def arbol_temporal(con_stats=True):
    d = tempfile.mkdtemp()
    os.makedirs(os.path.join(d, "scripts"))
    for f in ("estadisticas_espn.py", "lesiones_espn.py"):
        shutil.copy(os.path.join(ROOT, "scripts", f), os.path.join(d, "scripts", f))
    if con_stats:
        os.makedirs(os.path.join(d, "data", "estadisticas"))
        for f in ("jugadores_partidos.csv", "partidos_guardados.json"):
            shutil.copy(os.path.join(ROOT, "data", "estadisticas", f), os.path.join(d, "data", "estadisticas", f))
    return d


def correr(d, script, env):
    with mock.patch("urllib.request.urlopen", falso_urlopen), mock.patch("time.sleep"), \
            mock.patch.dict(os.environ, env):
        runpy.run_path(os.path.join(d, "scripts", script), run_name="__main__")


def leer(ruta):
    with open(ruta, encoding="utf-8") as f:
        return list(csv.DictReader(f))


class TestTirosESPN(unittest.TestCase):
    def test_csv_principal_intacto_y_tiros_aparte(self):
        d = arbol_temporal()
        try:
            principal = os.path.join(d, "data", "estadisticas", "jugadores_partidos.csv")
            antes = open(principal, encoding="utf-8").read()
            env = {"INICIO": "2026-12-20", "RELLENO_MAX": "3"}
            correr(d, "estadisticas_espn.py", env)
            despues = open(principal, encoding="utf-8").read()
            # 1) el CSV principal solo crece al final, con el mismo encabezado y las mismas columnas
            self.assertTrue(despues.startswith(antes))
            self.assertEqual(despues.splitlines()[0], antes.splitlines()[0])
            nuevas = [r for r in leer(principal) if r["partido_id"] == "999001"]
            self.assertEqual(len(nuevas), 4)
            self.assertEqual(nuevas[0]["triples"], "3.0")  # sigue siendo triples ANOTADOS
            # 2) tiros y faltas en el archivo aparte
            tiros = leer(os.path.join(d, "data", "estadisticas", "jugadores_partidos_tiros.csv"))
            j = [r for r in tiros if r["partido_id"] == "999001" and r["jugador_id"] == "11"][0]
            self.assertEqual((j["fgm"], j["fga"], j["tpm"], j["tpa"], j["ftm"], j["fta"], j["pf"]),
                             ("9.0", "17.0", "3.0", "8.0", "4.0", "5.0", "4.0"))
            dnp = [r for r in tiros if r["partido_id"] == "999001" and r["jugador_id"] == "12"][0]
            self.assertEqual((dnp["no_jugo"], dnp["fga"]), ("1", ""))
            # 3) relleno limitado: 1 partido nuevo + 3 antiguos
            self.assertEqual(len({r["partido_id"] for r in tiros}), 4)
            # 4) segunda corrida: no duplica nada en ninguno de los dos archivos (rellena 3 más)
            n_principal = len(leer(principal))
            correr(d, "estadisticas_espn.py", env)
            self.assertEqual(len(leer(principal)), n_principal)
            tiros2 = leer(os.path.join(d, "data", "estadisticas", "jugadores_partidos_tiros.csv"))
            claves = [(r["partido_id"], r["jugador_id"]) for r in tiros2]
            self.assertEqual(len(claves), len(set(claves)))
            self.assertEqual(len({r["partido_id"] for r in tiros2}), 7)
        finally:
            shutil.rmtree(d)

    def test_reintento_tras_corte_no_duplica(self):
        """Si la corrida anterior escribió filas pero no alcanzó a guardar el JSON de control, no se duplican."""
        d = arbol_temporal()
        try:
            env = {"INICIO": "2026-12-20", "RELLENAR_TIROS": "0"}
            correr(d, "estadisticas_espn.py", env)
            hechos = os.path.join(d, "data", "estadisticas", "partidos_guardados.json")
            ids = json.load(open(hechos))
            ids.remove("999001")
            json.dump(ids, open(hechos, "w"))  # simula el corte
            principal = os.path.join(d, "data", "estadisticas", "jugadores_partidos.csv")
            n = len(leer(principal))
            correr(d, "estadisticas_espn.py", env)
            self.assertEqual(len(leer(principal)), n)
        finally:
            shutil.rmtree(d)


class TestLesiones(unittest.TestCase):
    def test_historial_y_ultimo(self):
        d = arbol_temporal(con_stats=False)
        try:
            correr(d, "lesiones_espn.py", {})
            base = os.path.join(d, "data", "lesiones")
            ultimo = json.load(open(os.path.join(base, "ultimo.json")))
            carpetas = [x for x in os.listdir(base) if x != "ultimo.json"]
            self.assertEqual(len(carpetas), 1)
            archivos = os.listdir(os.path.join(base, carpetas[0]))
            self.assertEqual(len(archivos), 1)
            self.assertRegex(archivos[0], r"^\d{4}\.json$")
            self.assertEqual(json.load(open(os.path.join(base, carpetas[0], archivos[0]))), ultimo)
            self.assertIn("equipos", ultimo)
        finally:
            shutil.rmtree(d)


class TestCobertura(unittest.TestCase):
    def test_caso_real_20_12_milwaukee(self):
        betano = json.load(open(os.path.join(ROOT, "data", "2026-12-20", "1900_nba_completo.json")))
        motor = json.load(open(os.path.join(ROOT, "data", "motor", "2026-12-20", "1900.json")))
        ref = json.load(open(os.path.join(ROOT, "data", "referencia", "2026-12-20", "1900_nba_props.json")))
        registro = leer(os.path.join(ROOT, "data", "registro", "props.csv"))
        filas, alertas = COB.calcular(betano, motor, registro, ref, "2026-12-20")
        self.assertEqual(len(filas), 6)
        self.assertEqual([(f["partido"], t) for f, t, _ in alertas],
                         [("Milwaukee Bucks - Golden State Warriors", "sin_mercados_jugador_soportados")])
        mil = [f for f in filas if f["partido"].startswith("Milwaukee")][0]
        self.assertEqual((mil["mercados_jugador"], mil["mercados_soportados"], mil["props_motor"], mil["registradas"]),
                         (9, 0, 0, 0))

    def test_mapa_igual_al_del_motor(self):
        self.assertIn("total points", COB.MAPA)
        self.assertIn("attempted", COB.EXCLUIR)
        self.assertFalse(COB._soportado("Total Field Goals Attempted [X]"))
        self.assertTrue(COB._soportado("Total Points [X]"))

    def test_alertas_de_registro_y_referencia(self):
        ev = {"name": "A - B", "homeTeam": "A", "awayTeam": "B", "startTime": "2026-12-21T23:00:00Z", "isLive": False,
              "markets": [{"name": "Total Points", "selections": [{"player": "X", "price": 1.9}]}]}
        motor = {"props": [{"partido": "A - B"}] * 10}
        filas, alertas = COB.calcular({"partidos": [ev]}, motor, [], {"partidos": [{"home_team": "C", "away_team": "D",
                                                                                    "bookmakers": [1]}]}, "2026-12-21")
        self.assertEqual(sorted(t for _, t, _ in alertas), ["sin_referencia", "sin_registro"])
        ev2 = dict(ev, isLive=True)  # en vivo: no se espera registro
        _, alertas = COB.calcular({"partidos": [ev2]}, motor, [], {}, "2026-12-21")
        self.assertEqual([t for _, t, _ in alertas], [])

    def test_guardar_no_escribe_en_simulacion(self):
        with tempfile.TemporaryDirectory() as d, mock.patch.object(COB, "DIR", d), \
                mock.patch.object(COB, "ALERTAS", os.path.join(d, "alertas.csv")):
            from datetime import datetime
            from zoneinfo import ZoneInfo
            t = datetime(2026, 12, 21, 16, 50, tzinfo=ZoneInfo("America/Santiago"))
            f = {"partido": "A - B", "inicio": "x"}
            COB.guardar([f], [(f, "sin_registro", "d")], t, escribir=False)
            self.assertEqual(os.listdir(d), [])
            COB.guardar([f], [(f, "sin_registro", "d")], t, escribir=True)
            self.assertTrue(os.path.exists(os.path.join(d, "2026-12-21", "1650.json")))
            self.assertEqual(len(leer(os.path.join(d, "alertas.csv"))), 1)


if __name__ == "__main__":
    unittest.main()
