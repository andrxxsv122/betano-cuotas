"""Archivos que lee el panel "Prop Lab Fútbol" (carpeta panel_futbol/):
  datos.json     partidos y selecciones del motor (compacto)
  registro.json  resumen del registro de prueba
  backtest.json  resumen del backtest
"""
import json
import os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DEST = os.path.join(ROOT, "panel_futbol")
os.makedirs(DEST, exist_ok=True)
m = json.load(open(os.path.join(ROOT, "data", "motor_futbol", "ultimo.json"), encoding="utf-8"))

props = []
for p in m["props"]:
    if p["categoria"] == "Sin datos" or not 1.08 <= p["cuota"] <= 8:
        continue
    props.append({
        "e": p["evento"], "m": p["mercado"], "j": p.get("jugador"), "eq": p.get("equipo"), "l": p["lado"],
        "ln": p["linea"], "c": p["cuota"], "pi": p["implicita"], "pm": p.get("prob_modelo"),
        "pb": p.get("prob_betano_sin_margen"), "pr": p.get("prob_ref"), "rc": p.get("ref_casas") or [],
        "rr": p.get("ref_real"), "pf": p.get("prob_final"), "pt": p.get("puntos"), "cat": p["categoria"],
        "ab": p.get("alarmas_bloqueo") or [], "al": p.get("alarmas") or [], "av": p.get("avisos") or [],
        "f5": p.get("frec_ult5_betano"), "v5": p.get("valores_ult5"), "t5": p.get("titular_ult5"),
        "mu": p.get("mu"), "me": p.get("min_esp"), "pos": p.get("posicion"),
    })
salida = {"generado": m["generado"], "betano": m.get("betano_generado"), "referencia": m.get("referencia_generado"),
          "partidos": m["partidos"], "props": props}
with open(os.path.join(DEST, "datos.json"), "w", encoding="utf-8") as f:
    json.dump(salida, f, ensure_ascii=False, separators=(",", ":"))
for src, dst in ((os.path.join(ROOT, "data", "registro_futbol", "resumen.json"), "registro.json"),
                 (os.path.join(ROOT, "data", "backtest_futbol", "resumen.json"), "backtest.json")):
    if os.path.exists(src):
        d = json.load(open(src, encoding="utf-8"))
        d.pop("partidos_sin_espn", None)
        with open(os.path.join(DEST, dst), "w", encoding="utf-8") as f:
            json.dump(d, f, ensure_ascii=False, separators=(",", ":"))
print(f"{len(props)} selecciones → {DEST}/datos.json ({os.path.getsize(os.path.join(DEST, 'datos.json')) // 1024} KB)")
