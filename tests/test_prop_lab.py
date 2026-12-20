"""Pruebas del Prop Lab (sin red, sin créditos). Correr desde la raíz del repo:
    python -m unittest discover -s tests -v
"""
import csv
import json
import os
import sys
import tempfile
import unittest
from datetime import date, datetime, timedelta, timezone

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "scripts"))
import cierre_necesario as CN  # noqa: E402
import estados as EST  # noqa: E402
import reglas as RG  # noqa: E402
import reporte_diario as REP  # noqa: E402

CSV = os.path.join(ROOT, "data", "registro", "props.csv")
SNAP = os.path.join(ROOT, "data", "motor", "2026-12-19", "1647.json")


def prop(**kw):
    base = {"jugador": "X", "stat": "pts", "linea": 10.5, "lado": "menos", "cuota": 1.9, "casas_ref": ["a", "b", "c"],
            "casas_dos": 3, "prob_justa": 0.55, "puntos": 2.4, "puntos_bajo": 1.0, "lesion": None, "bajas_nuevas": [],
            "historial_betano": None, "stats": {"L10": "6/10", "min5": 30.0, "ultimo_partido": "2026-12-17"}}
    base.update(kw)
    return base


class TestReglas(unittest.TestCase):
    hoy = date(2026, 12, 19)

    def test_clases_basicas(self):
        self.assertEqual(RG.evaluar(prop(), self.hoy)[1], "buena")
        self.assertEqual(RG.evaluar(prop(puntos=1.0), self.hoy)[1], "limpia")
        self.assertEqual(RG.evaluar(prop(puntos=7, puntos_bajo=6.5), self.hoy)[1], "valor")
        self.assertEqual(RG.evaluar(prop(puntos=7, puntos_bajo=2), self.hoy)[1], "buena")  # v2: sin tope de 6 (congelado)
        self.assertEqual(RG.evaluar(prop(puntos=-1), self.hoy)[1], "sin ventaja")
        self.assertEqual(RG.evaluar(prop(puntos=None, prob_justa=None), self.hoy)[1], "sin referencia")

    def test_alarmas_sacan_de_clase(self):
        self.assertEqual(RG.evaluar(prop(casas_dos=1), self.hoy), (["precio estimado"], "leve"))
        self.assertEqual(RG.evaluar(prop(stats={"L10": "4/10", "min5": 30, "ultimo_partido": "2026-12-17"}), self.hoy)[1], "leve")
        al, _ = RG.evaluar(prop(stats={"L10": "6/10", "min5": 30, "ultimo_partido": "2026-12-01"}), self.hoy)
        self.assertEqual(al, ["sin jugar 18 dias"])

    def test_ref_tipo(self):
        self.assertEqual(RG.ref_tipo(0, 0), "sin referencia")
        self.assertEqual(RG.ref_tipo(4, 1), "estimada")
        self.assertEqual(RG.ref_tipo("3", "2"), "observada")

    @unittest.skipUnless(os.path.exists(SNAP) and os.path.exists(CSV), "faltan datos del 19/12")
    def test_reproduce_registro_del_19_12(self):
        """El módulo único reproduce exactamente la clase y las alarmas que el registro antiguo guardó el 19/12."""
        m = json.load(open(SNAP, encoding="utf-8"))
        idx = {(EST.norm(p["jugador"]), p["stat"], float(p["linea"]), p["lado"]): p for p in m["props"]}
        filas = [r for r in csv.DictReader(open(CSV, encoding="utf-8")) if r["registrado"].startswith("2026-12-19T16:4")]
        self.assertGreater(len(filas), 1000)
        distintas = 0
        for r in filas:
            p = idx[(EST.norm(r["jugador"]), r["stat"], float(r["linea"]), r["lado"])]
            al, cl = RG.evaluar(p, date(2026, 12, 19))
            if cl != r["clase"] or "; ".join(al) != r["alarmas"]:
                distintas += 1
        self.assertEqual(distintas, 0)

    @unittest.skipUnless(os.path.exists(CSV), "falta props.csv")
    def test_clase_coherente_con_columnas_v2(self):
        """En todo el registro v2, la clase guardada es la que dan puntos/casas/alarmas guardados."""
        malas = 0
        for r in csv.DictReader(open(CSV, encoding="utf-8")):
            if r["reglas"] != RG.VERSION_REGLAS:
                continue
            p = {"puntos": float(r["puntos"]) if r["puntos"] else None,
                 "puntos_bajo": float(r["puntos_bajo"]) if r["puntos_bajo"] else None,
                 "casas_ref": ["c"] * int(r["casas"] or 0)}
            malas += RG.clase(p, [r["alarmas"]] if r["alarmas"] else []) != r["clase"]
        self.assertEqual(malas, 0)


class TestEstados(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.NamedTemporaryFile("w", suffix=".csv", delete=False, encoding="utf-8")
        w = csv.DictWriter(self.tmp, fieldnames=["fecha", "equipo", "jugador", "no_jugo", "pts", "reb", "ast", "triples", "rob", "tap"])
        w.writeheader()
        w.writerow({"fecha": "2026-12-18", "equipo": "BOS", "jugador": "Jugador A", "no_jugo": "0", "pts": "10", "reb": "5", "ast": "3", "triples": "2", "rob": "1", "tap": "0"})
        w.writerow({"fecha": "2026-12-18", "equipo": "BOS", "jugador": "Jugador B", "no_jugo": "1", "pts": "", "reb": "", "ast": "", "triples": "", "rob": "", "tap": ""})
        w.writerow({"fecha": "2026-12-18", "equipo": "BOS", "jugador": "Jugador C", "no_jugo": "0", "pts": "8", "reb": "", "ast": "1", "triples": "0", "rob": "0", "tap": "0"})
        self.tmp.close()
        self.idx = EST.IndiceESPN(self.tmp.name)

    def tearDown(self):
        os.unlink(self.tmp.name)

    def fila(self, jug, stat="pts", linea="9.5", lado="mas", equipo="BOS", fecha="2026-12-18", resultado=""):
        return {"jugador": jug, "equipo": equipo, "fecha_et": fecha, "stat": stat, "linea": linea, "lado": lado,
                "cuota": "2.0", "resultado": resultado}

    def test_estados(self):
        self.assertEqual(EST.decidir(self.fila("Jugador A"), self.idx)["estado"], "liquidada")
        self.assertEqual(EST.decidir(self.fila("Jugador A"), self.idx)["resultado"], "ganada")
        self.assertEqual(EST.decidir(self.fila("Jugador A", linea="10"), self.idx)["estado"], "empate")
        d = EST.decidir(self.fila("Jugador B"), self.idx)
        self.assertEqual((d["resultado"], d["estado"]), ("anulada", "no_jugo"))
        d = EST.decidir(self.fila("Jugador Z"), self.idx)
        self.assertEqual((d["resultado"], d["estado"]), ("", "por_verificar"))  # fila faltante NO se anula
        d = EST.decidir(self.fila("Jugador A", equipo="NY", fecha="2026-12-19"), self.idx)
        self.assertEqual((d["resultado"], d["estado"]), ("", "pendiente"))
        self.assertEqual(EST.decidir(self.fila("Jugador C", stat="reb"), self.idx)["estado"], "fallo_datos")

    def test_vista_derivada_no_modifica(self):
        r = self.fila("Jugador Z", resultado="anulada")
        copia = dict(r)
        self.assertEqual(EST.derivado(r, self.idx)[0], "por_verificar")
        self.assertEqual(EST.derivado(self.fila("Jugador B", resultado="anulada"), self.idx)[0], "no_jugo")
        self.assertEqual(r, copia)


class TestReporte(unittest.TestCase):
    @unittest.skipUnless(os.path.exists(CSV), "falta props.csv")
    def test_una_por_jugador_coincide_con_resumen(self):
        filas = list(csv.DictReader(open(CSV, encoding="utf-8")))
        v2 = [r for r in filas if r["reglas"] == RG.VERSION_REGLAS and r["resultado"] in ("ganada", "perdida")
              and r["fecha_et"] <= "2026-12-18"]
        sel = REP.una_por_jugador(v2)
        m = REP.metricas(sel)
        self.assertEqual(m["n"], 239)
        self.assertEqual(m["neto_clp"], 131900)          # verificado en la auditoría del 19/12
        self.assertEqual(m["sin_mejor_dia"]["neto_clp"], -8300)
        self.assertEqual(m["mejor_dia"]["fecha"], "2026-12-13")
        obs = REP.metricas([r for r in sel if RG.ref_tipo(r["casas"], r["casas_dos"]) == "observada"])
        self.assertEqual((obs["n"], obs["neto_clp"]), (111, 200))

    def test_ic_reproducible(self):
        xs = [{"resultado": "ganada" if i % 2 else "perdida", "ganancia": "1.0" if i % 2 else "-1", "prob_justa": "0.5",
               "cuota": "2.0", "fecha_et": f"2026-12-{10 + i % 3}", "partido": f"P{i % 6}", "clv": ""} for i in range(30)]
        self.assertEqual(REP.metricas(xs)["ic95_roi_por_partido"], REP.metricas(xs)["ic95_roi_por_partido"])


class TestCierre(unittest.TestCase):
    def test_idempotente(self):
        ahora = datetime(2026, 12, 19, 23, 40, tzinfo=timezone.utc)
        ini = (ahora + timedelta(minutes=60)).isoformat().replace("+00:00", "Z")
        base = {"clase": "buena", "resultado": "", "cuota_cierre": "", "inicio": ini, "partido": "A - B"}
        self.assertEqual(len(CN.pendientes([base], ahora, 150)), 1)
        self.assertEqual(len(CN.pendientes([{**base, "cuota_cierre": "1.8"}], ahora, 150)), 0)  # ya tiene cierre
        self.assertEqual(len(CN.pendientes([{**base, "clase": "leve"}], ahora, 150)), 0)
        lejos = (ahora + timedelta(minutes=300)).isoformat().replace("+00:00", "Z")
        self.assertEqual(len(CN.pendientes([{**base, "inicio": lejos}], ahora, 150)), 0)


if __name__ == "__main__":
    unittest.main()


class TestPanel(unittest.TestCase):
    def test_cabecera_usa_estados(self):
        """La cabecera de Registro toma pendientes/por verificar de la vista de estados y no usa ceros de respaldo."""
        s = open(os.path.join(ROOT, "panel", "index.html"), encoding="utf-8").read()
        i = s.index("function pintarReg(){")
        cab = s[i:s.index("h+=bloqueCLP();", i)]
        self.assertIn("es.pendiente", cab)
        self.assertIn("es.por_verificar", cab)
        self.assertNotIn("R.pendientes", cab)
        self.assertIn("clpf(v.unidades)", cab)
