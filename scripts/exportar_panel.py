"""Convierte data/motor/ultimo.json en el archivo compacto que lee el panel (panel/datos.json).

Incluye las props con referencia y las líneas más/menos de Betano sin referencia.
"""
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
src = json.load(open(os.path.join(ROOT, "data", "motor", "ultimo.json"), encoding="utf-8"))
destino = sys.argv[1] if len(sys.argv) > 1 else os.path.join(ROOT, "panel", "datos.json")


def frac(t):
    if not t:
        return None
    a, b = t.split("/")
    return [int(a), int(b)]


props = []
for p in src["props"]:
    st = p.get("stats")
    if not st or (p["ventaja"] is None and p["tipo"] != "mas/menos" and p.get("prob_modelo") is None):
        continue
    props.append({
        "partido": p["partido"], "inicio": p["inicio"], "jugador": p["jugador"], "equipo": st["equipo"],
        "stat": p["stat"], "linea": p["linea"], "lado": p["lado"], "tipo": p["tipo"], "cuota": p["cuota"],
        "pj": p["prob_justa"], "puntos": p.get("puntos"), "pb": p.get("puntos_bajo"), "ev": p["ventaja"], "casas": p["casas_ref"],
        "c2": p.get("casas_dos", 0), "pm": p.get("prob_modelo"), "ptm": p.get("puntos_modelo"), "hb": p.get("historial_betano"), "lm": p.get("linea_mercado"), "les": p.get("lesion"), "bajas": p.get("bajas_nuevas") or [],
        "bj": p.get("betano_justa"), "mb": p.get("margen_betano"),
        # desde el 19/12/2026: clase y alarmas congeladas del motor (el panel ya no las recalcula)
        "clase": p.get("clase"), "al": p.get("alarmas"), "rt": p.get("ref_tipo"), "reglas": p.get("reglas"),
        "L5": frac(st["L5"]), "L10": frac(st["L10"]), "L15": frac(st["L15"]), "T": frac(st["temporada"]),
        "u10": st["ult10"], "r10": st["rivales10"], "piso": st["piso10"], "prom": st["prom10"],
        "min": st["min5"], "ultimo": st["ultimo_partido"], "rival": st.get("rival_hoy"), "vsr": st.get("vs_rival"),
    })
salida = {"generado": src["generado"], "betano": src["betano_generado"], "referencia": src["referencia"],
          "version_reglas": src.get("version_reglas"), "reglas_texto": src.get("reglas_texto"),
          "lesiones": src.get("lesiones_generado"),
          "props": props}
os.makedirs(os.path.dirname(destino), exist_ok=True)
with open(destino, "w", encoding="utf-8") as f:
    json.dump(salida, f, ensure_ascii=False, separators=(",", ":"))
print(f"{len(props)} props → {destino} ({os.path.getsize(destino)//1024} KB)")
