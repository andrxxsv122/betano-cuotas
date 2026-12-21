"""Pruebas sin red del cierre v2 (desde el 21/12/2026): python -m unittest discover -s tests -v"""
import json
import os
import sys
import tempfile
import unittest
from datetime import datetime, timedelta, timezone

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "scripts"))
import cierre_necesario as CN  # noqa: E402
import registro as REG  # noqa: E402

T0 = datetime(2026, 12, 21, 23, 0, tzinfo=timezone.utc)  # 20:00 Chile


def fila(**kw):
    base = {"clase": "buena", "resultado": "", "cuota_cierre": "", "partido": "Miami Heat - Sacramento Kings",
            "inicio": "2026-12-21T23:00:00.000Z"}
    base.update(kw)
    return base


class TestCompuerta(unittest.TestCase):
    def test_frecuencia_distinta_de_ventana(self):
        # 150 min antes ya NO se elige (era el método anterior); 25 min antes sí.
        self.assertEqual(CN.objetivo([fila()], T0 - timedelta(minutes=150), 10, 30), [])
        self.assertEqual(len(CN.objetivo([fila()], T0 - timedelta(minutes=25), 10, 30)), 1)

    def test_bordes_de_compuerta(self):
        self.assertEqual(len(CN.objetivo([fila()], T0 - timedelta(minutes=30), 10, 30)), 1)
        self.assertEqual(CN.objetivo([fila()], T0 - timedelta(minutes=31), 10, 30), [])
        self.assertEqual(len(CN.objetivo([fila()], T0 - timedelta(minutes=10), 10, 30)), 1)
        self.assertEqual(CN.objetivo([fila()], T0 - timedelta(minutes=9), 10, 30), [])
        self.assertEqual(CN.objetivo([fila()], T0 + timedelta(minutes=1), 10, 30), [])  # ya empezó

    def test_solo_recomendables_sin_cierre_ni_resultado(self):
        a = T0 - timedelta(minutes=20)
        self.assertEqual(CN.objetivo([fila(clase="leve")], a, 10, 30), [])
        self.assertEqual(CN.objetivo([fila(cuota_cierre="1.9")], a, 10, 30), [])
        self.assertEqual(CN.objetivo([fila(resultado="ganada")], a, 10, 30), [])

    def test_un_intento_por_partido(self):
        f = fila()
        hecho = {(f["partido"], f["inicio"])}
        self.assertEqual(CN.objetivo([f], T0 - timedelta(minutes=20), 10, 30, hecho), [])

    def test_agrupa_por_partido(self):
        fs = [fila(), fila(clase="limpia"), fila(partido="Boston Celtics - Detroit Pistons")]
        objs = CN.objetivo(fs, T0 - timedelta(minutes=20), 10, 30)
        self.assertEqual(len(objs), 2)
        self.assertEqual(sorted(o["props_recomendables"] for o in objs), [1, 2])

    def test_reserva_de_creditos(self):
        objs = [{"partido": str(i)} for i in range(3)]
        self.assertEqual(len(CN.recortar_por_credito(objs, 100, 6, 20)), 3)
        self.assertEqual(len(CN.recortar_por_credito(objs, 32, 6, 20)), 2)  # 32-20=12 -> 2 partidos
        self.assertEqual(CN.recortar_por_credito(objs, 25, 6, 20), [])
        self.assertEqual(CN.recortar_por_credito(objs, None, 6, 20), [])  # sin saldo verificable

    def test_interruptor_por_defecto_pausado(self):
        with tempfile.TemporaryDirectory() as d:
            self.assertEqual(CN.estado_interruptor(os.path.join(d, "no_existe")), "pausado")
            p = os.path.join(d, "x")
            open(p, "w").write("activo\n# comentario")
            self.assertEqual(CN.estado_interruptor(p), "activo")

    def test_saldo_toma_el_archivo_mas_reciente(self):
        with tempfile.TemporaryDirectory() as d:
            for carpeta, nombre, saldo in [("2026-12-20", "1900_nba_props.json", 333),
                                           ("2026-12-20", "0900_nba_props.json", 400),
                                           ("2026-12-19", "2300_nba_props.json", 999)]:
                os.makedirs(os.path.join(d, "data", "referencia", carpeta), exist_ok=True)
                json.dump({"credito": {"restantes": str(saldo)}},
                          open(os.path.join(d, "data", "referencia", carpeta, nombre), "w"))
            self.assertEqual(CN.saldo_creditos(d)[0], 333)


class TestCaptura(unittest.TestCase):
    def ev(self, min_b, min_r=None, **kw):
        cap = T0 - timedelta(minutes=min_b)
        ref = T0 - timedelta(minutes=min_r) if min_r is not None else None
        return REG.evaluar_captura(T0, cap, ref, **kw)

    def test_objetivo_y_tardia(self):
        a, cal, mot, mb, mr, ref = self.ev(22, 21)
        self.assertTrue(a)
        self.assertEqual((cal, mot, mb, mr, ref), ("objetivo", "ok", 22.0, 21.0, True))
        self.assertEqual(self.ev(8, 7)[1], "tardia")

    def test_nunca_posterior_al_inicio(self):
        for m in (0, -1, -30):
            a, _, mot, *_ = self.ev(m, m)
            self.assertFalse(a)
            self.assertEqual(mot, "posterior_al_inicio")
        a, _, mot, *_ = self.ev(20, 19, en_vivo=True)
        self.assertFalse(a)
        self.assertEqual(mot, "posterior_al_inicio")

    def test_rechaza_lejos_del_inicio(self):
        self.assertEqual(self.ev(150, 149)[2], "demasiado_temprano")
        self.assertEqual(self.ev(31, 30)[2], "demasiado_temprano")
        self.assertEqual(self.ev(4.9, 4)[2], "demasiado_cerca_del_inicio")

    def test_referencia_posterior_o_antigua_no_da_clv(self):
        a, _, mot, _, _, ref = self.ev(10, -1)
        self.assertTrue(a)
        self.assertFalse(ref)
        self.assertEqual(mot, "ref_posterior_al_inicio")
        gen = T0 - timedelta(minutes=25)
        a, _, mot, _, _, ref = REG.evaluar_captura(T0, T0 - timedelta(minutes=22), T0 - timedelta(hours=4), obj_generado=gen)
        self.assertTrue(a)
        self.assertFalse(ref)
        self.assertEqual(mot, "ref_ausente_o_antigua")

    def test_captura_vieja_es_error_tecnico(self):
        gen = T0 - timedelta(minutes=25)
        a, _, mot, *_ = REG.evaluar_captura(T0, T0 - timedelta(hours=4), None, obj_generado=gen)
        self.assertFalse(a)
        self.assertEqual(mot, "captura_betano_anterior_a_esta_corrida")

    def test_columnas_nuevas_al_final(self):
        nuevas = ["cierre_capturado", "cierre_min_antes", "cierre_ref_min_antes", "cierre_calidad", "cierre_metodo"]
        self.assertEqual(REG.COLS[-5:], nuevas)
        self.assertEqual(REG.COLS.index("version_liquidacion"), len(REG.COLS) - 6)


if __name__ == "__main__":
    unittest.main()
