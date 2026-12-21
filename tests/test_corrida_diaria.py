"""Pruebas sin red del control de la corrida diaria (desde el 21/12/2026)."""
import os
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "scripts"))
import corrida_diaria as CD  # noqa: E402

HOY = "2026-12-21"
MOTOR = {"generado": "2026-12-21T16:48:00-03:00", "props": [{}] * 500}
BETANO = {"generado": "2026-12-21T16:46:00-03:00", "partidos": [{}] * 5}
RES = {"reporte": {"x": 1}, "estados": {"x": 1}}
REG = [{"registrado": "2026-12-21T16:48-03:00"}] * 400 + [{"registrado": "2026-12-20T19:00-03:00"}] * 10


class TestCorridaDiaria(unittest.TestCase):
    def test_una_por_dia(self):
        marcas = [{"fecha": HOY, "estado": "incompleta"}]
        self.assertFalse(CD.completa_hoy(marcas, HOY))  # una incompleta no bloquea el reintento
        self.assertTrue(CD.completa_hoy(marcas + [{"fecha": HOY, "estado": "ok"}], HOY))
        self.assertTrue(CD.completa_hoy([{"fecha": HOY, "estado": "sin_partidos"}], HOY))
        self.assertFalse(CD.completa_hoy([{"fecha": "2026-12-20", "estado": "ok"}], HOY))

    def test_completa(self):
        est, det, m = CD.evaluar_cierre(HOY, MOTOR, BETANO, REG, RES, {"eventos_api_12h": 5})
        self.assertEqual((est, det), ("ok", ""))
        self.assertEqual(m["filas_registradas_hoy"], 400)

    def test_motor_o_betano_viejos(self):
        est, det, _ = CD.evaluar_cierre(HOY, {**MOTOR, "generado": "2026-12-20T19:00:38-03:00"}, BETANO, REG, RES, {})
        self.assertEqual(est, "incompleta")
        self.assertIn("motor no es de hoy", det)
        est, det, _ = CD.evaluar_cierre(HOY, MOTOR, {**BETANO, "generado": "2026-12-20T19:00:07-03:00"}, REG, RES, {})
        self.assertIn("Betano no es de hoy", det)

    def test_registro_vacio_con_partidos(self):
        est, det, _ = CD.evaluar_cierre(HOY, MOTOR, BETANO, REG[400:], RES, {})
        self.assertEqual(est, "incompleta")
        self.assertIn("no se registró ninguna hoy", det)

    def test_betano_vacio_por_error(self):
        est, det, _ = CD.evaluar_cierre(HOY, {**MOTOR, "props": []}, {**BETANO, "partidos": []}, REG[400:], RES,
                                        {"eventos_api_12h": 6})
        self.assertEqual(est, "incompleta")
        self.assertIn("Betano trae 0 partidos", det)

    def test_dia_sin_partidos(self):
        est, det, _ = CD.evaluar_cierre(HOY, {**MOTOR, "props": []}, {**BETANO, "partidos": []}, REG[400:], RES,
                                        {"eventos_api_12h": 0})
        self.assertEqual((est, det), ("sin_partidos", ""))

    def test_resumen_incompleto(self):
        est, det, _ = CD.evaluar_cierre(HOY, MOTOR, BETANO, REG, {"reporte": {}}, {})
        self.assertEqual(est, "incompleta")
        self.assertIn("resumen.json", det)

    def test_fecha_en_hora_de_chile(self):
        # 01:30 UTC del 22/12 = 22:30 del 21/12 en Chile
        self.assertEqual(CD._fecha_local("2026-12-22T01:30:00Z"), HOY)


if __name__ == "__main__":
    unittest.main()
