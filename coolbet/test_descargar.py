import datetime as dt, os, sys, unittest
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import descargar as d
H = dt.datetime(2026, 12, 25, 18, tzinfo=dt.timezone.utc)
def ev(i, a, b, t="2026-12-26T12:30:00Z", s="soccer_epl"):
    return dict(id=i, home_team=a, away_team=b, commence_time=t, sport_key=s)
E = [ev("1", "Manchester United", "Nottingham Forest"), ev("2", "Newcastle United", "Manchester City"), ev("3", "Viejo", "Pasado", "2026-12-25T17:00:00Z")]
class Falso(d.Cliente):
    def __init__(s, tope=5, reserva=100, saldo=249): super().__init__("K", tope, reserva); s.saldo = saldo; s.rutas = []
    def get(s, ruta, precio, **p):
        s.rutas.append(ruta); s.gastado += precio
        if ruta.endswith("/events"): return E
        if ruta.endswith("/markets"): return dict(bookmakers=[dict(key="coolbet", markets=[dict(key="btts")])])
        return [dict(E[0], bookmakers=[dict(key="coolbet", markets=[dict(key="h2h", outcomes=[dict(name=n, price=c) for n, c in (("Manchester United", 2.0), ("Nottingham Forest", 4.0), ("Draw", 3.8))])]),
                                       dict(key="otra", markets=[dict(key="h2h", outcomes=[dict(name="x", price=9.0)])])])]
class T(unittest.TestCase):
    def test_elegir(s):
        s.assertEqual([e["id"] for e in d.elegir(E, ["nottingham - manchester united"])], ["1"])
        s.assertEqual([e["id"] for e in d.elegir(E, ["Newcastle"])], ["2"])
        for t in ("Manchester", "United", "Inexistente"):
            with s.assertRaises(d.Alto): d.elegir(E, [t])
    def test_margen(s):
        f = d.filas(E[0], [dict(key="h2h", outcomes=[dict(name="Manchester United", price=2.0), dict(name="Nottingham Forest", price=4.0), dict(name="Draw", price=3.8)])])
        s.assertAlmostEqual(f[0]["margen"], .5 + .25 + 1 / 3.8 - 1); s.assertAlmostEqual(sum(x["sin_margen"] for x in f), 1)
        f = d.filas(E[0], [dict(key="h2h", outcomes=[dict(name="Manchester United", price=2.0), dict(name="Draw", price=3.8)])])
        s.assertTrue(all(x["margen"] is None and x["sin_margen"] is None for x in f))
    def test_handicap(s):
        o = [dict(name="Manchester United", price=1.9, point=-0.5), dict(name="Nottingham Forest", price=2.0, point=0.5),
             dict(name="Manchester United", price=1.4, point=0.5), dict(name="Nottingham Forest", price=2.9, point=-0.5)]
        f = d.filas(E[0], [dict(key="alternate_spreads", outcomes=o)])
        s.assertAlmostEqual(f[0]["margen"], 1 / 1.9 + 1 / 2.0 - 1); s.assertAlmostEqual(f[2]["margen"], 1 / 1.4 + 1 / 2.9 - 1)
    def test_total(s):
        f = d.filas(E[0], [dict(key="totals", outcomes=[dict(name="Over", price=1.9, point=2.5), dict(name="Under", price=1.9, point=2.5), dict(name="Over", price=1.3, point=1.5)])])
        s.assertIsNotNone(f[0]["margen"]); s.assertIsNone(f[2]["margen"])
    def test_corrida(s):
        a = Falso(); r = d.correr(dict(deporte="premier", partidos=["Forest"], mercados=["h2h"], listar=True), a, H)
        s.assertEqual((len(r["filas"]), a.gastado, r["disponibles"]), (3, 2, {"Manchester United - Nottingham Forest": ["btts"]}))
    def test_frenos(s):
        for a, p in ((Falso(tope=2), {}), (Falso(saldo=102), {}), (Falso(), dict(partidos=["Viejo"])), (Falso(), dict(listar=True))):
            with s.assertRaises(d.Alto): d.correr(dict(deporte="premier", **p), a, H)
            s.assertEqual(a.gastado, 0)
    def test_freno_cliente(s):
        c = d.Cliente("K", 1, 100)
        with s.assertRaises(d.Alto): c.get("x", 2)
        c = d.Cliente("K", 5, 100); c.saldo = 100
        with s.assertRaises(d.Alto): c.get("x", 1)
unittest.main()
