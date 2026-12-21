# Motor NBA congelado · `NBA-v1.3-rep-20261220`

Copia congelada del motor que produjo la jornada del 20/12/2026 (versión congelada 19:25 CL) y la prueba hacia atrás de la auditoría. **No es el motor validado el 05/12** (ver `02_versiones_v13.md`). No se modificó ninguna línea de código para congelarlo: los archivos son byte a byte los ejecutados.

## Archivos (SHA-256)
| Archivo | Función | SHA-256 |
|---|---|---|
| `sim.py` | Inventario Betano + simulación del 20/12 + alarmas | `1a8909ba7a1407b467cfdcbd627e9a8f55092c3a82816c546ebc8bf910046fa4` |
| `atl1219.py` | Box score ATL–ORL 19/12 cargado a mano (sin minutos) | `f3ba36a15ca6fced91eaf1e90cb93a0a1bf483c68ef2318c1214b43f2fda3159` |
| `bt.py` | Prueba hacia atrás 30/11–18/12 (`base` = motor actual, `noblow` = sin recorte por paliza) | `32a2aaf91128c5e69a5e752ce39676aadfa405b7f5dcf5426cc98653a5a1bf24` |
| `eval.py` | Métricas del backtest (Brier, calibración, ROI, reglas de valor) | `7f8c9c7b988d6bcf779b7ced1bb08fa06926272c2718825db5b009ca67cda765` |
| `auditoria_analisis.py` | Filtros en cascada, top 30, 777 líneas, cercanía | `3acfe38a397d467b9d54e93762a46e357c2935308ddd78b6ddcdaa35d5fafc86` |

## Parámetros (todos dentro del código; ninguno externo)
| Parámetro | Valor |
|---|---|
| Iteraciones | 20.000 por partido (`N`) |
| Semilla | `20261220` (`numpy.random.default_rng`), una sola secuencia por corrida |
| Minutos base | 50 % media de los últimos 3 + 50 % media de los últimos 10 partidos con minutos > 0; ruido Normal(0, 3); recorte 0–48 |
| Recorte por paliza | margen local ~ Normal(−spread, 13,9); si \|margen\| > 15, minutos de titulares (titular en ≥ 50 % de los últimos 5) × (1 − min(0,25; 0,25·(\|m\|−15)/15)). Variante `noblow` lo omite |
| Tasa por minuto | por componente: un partido al azar de los últimos 15 (bootstrap) encogido 50 % hacia la media de esos 15 |
| Distribución | Poisson(tasa × minutos × multiplicador), suma de componentes para combinados (PRA, P+R, P+A, R+A, R+T) |
| Ritmo | total Betano / promedio de totales de los últimos 10 partidos de cada equipo × Uniforme(0,94; 1,06) |
| Factor común reb/ast | Normal(1; 0,08) por iteración, compartido por los dos equipos |
| Líneas principales 20/12 | fijadas en `MAIN` (resumen Betano 18:41 CL). En `bt.py`: la cuota del hándicap/total más cercana a 1,90 |
| Mercado ajustado | O/U: inversas normalizadas con los dos lados (1,06 si hay un solo lado). Hitos: 1/c ÷ 1,08 (c ≤ 1,40), 1,10 (≤ 1,60), 1,15 (> 1,60), tope 0,99 |
| Mezcla | final = 0,35 · sim + 0,65 · mercado ajustado |
| Conservador | minutos −2,5 (lado Más) o +2,5 (lado Menos), misma mezcla |
| Valor | ventaja conservadora ≥ +0,06 sobre 1/cuota |
| Alarmas | crítica: jugador OUT/Q/DTD o sin datos; importante: compañero Q, cambio de minutos > 25 % (L3 vs L10), baja nueva (OUT con ≥ 20 min en los 2 últimos partidos), ≥ 2 casos al ras en 10; contextual: ATL B2B, conteos bajos |
| Estados de lesiones | copia ESPN 20/12 14:33 CL, escrita en `OUT` y `DUDA` dentro de `sim.py` |

## Dependencias
Python 3.13.18 · numpy 2.5.3 · pandas 3.0.5 (scikit-learn 1.9.1 solo para M2, que no se ejecutó). Con otra versión de numpy el generador Poisson puede producir otra secuencia: para comparar bit a bit usar estas versiones.

## Insumos (no copiados al proyecto; inmutables en git)
| Insumo | Ubicación | SHA-256 |
|---|---|---|
| Corte Betano 18:42 (CLE–UTA, MIA–SAC, NOP–SAS, ATL–OKC) → `lote1.json` | `andrxxsv122/betano-cuotas`, commit `09eb92da80a79ecd50a00ebbc6c41cc63f1dc95b`, `data/2026-12-20/1842_nba_completo.json` | `8a8dea38bafbb40a76ed25848ba37d8ce906a67c8024da8b39c3f48b926fe21a` |
| Corte Betano 18:43 (MIL–GSW, BOS–DET, LAC–IND) → `lote2.json` | mismo commit, `data/2026-12-20/1843_nba_completo.json` | `6c90b87e4c030b75de2f582dacd2e26b4664162121649641ea37e5bd0511c476` |
| Box scores hasta el 18/12 | rama `prop-lab`, commit `1fe776ddf9a6b42daf47f88cea315a46472dc32e`, `data/estadisticas/jugadores_partidos.csv` (copia también en `datos/`) | `4ee0f5fc747e86d9abd546753c239a6ca388bab63c57c0dfb9716f911e8f22e2` |
| Cortes históricos del backtest | mismo commit de `main`, `data/2026-11-30` … `data/2026-12-18`, archivos `*_nba_completo.json` (último corte anterior al inicio de cada partido) | ver `cortes` en los CSV del backtest |
Riesgo: si el repositorio se borra o reescribe, los cortes de Betano dejan de estar disponibles. Solo el CSV de box scores está copiado en el proyecto.

## Reproducción (verificada el 20/12 19:20 CL)
```bash
pip install numpy==2.5.3 pandas==3.0.5
git clone https://github.com/andrxxsv122/betano-cuotas /home/claude/betano-cuotas
git -C /home/claude/betano-cuotas checkout 09eb92da80a79ecd50a00ebbc6c41cc63f1dc95b
mkdir -p /home/claude/w/src /home/claude/w/bt
cp motor_congelado/*.py /home/claude/w/src/
cp datos/jugadores_partidos.csv /home/claude/w/
cp /home/claude/betano-cuotas/data/2026-12-20/1842_nba_completo.json /home/claude/w/lote1.json
cp /home/claude/betano-cuotas/data/2026-12-20/1843_nba_completo.json /home/claude/w/lote2.json
cd /home/claude/w && sha256sum lote1.json lote2.json jugadores_partidos.csv   # comparar con la tabla
export PYTHONHASHSEED=0
python3 -B src/sim.py            # inventario_20261220.csv, props_sim_20261220.csv, meta.json
python3 -B src/bt.py base        # bt/bt_base.csv
python3 -B src/bt.py noblow      # bt/bt_noblow.csv
python3 -B src/eval.py base      # = backtest/salida_eval_motor_actual.txt
python3 -B src/auditoria_analisis.py
```
Las rutas absolutas (`/home/claude/w`, `/home/claude/betano-cuotas`) están escritas en el código; por eso se recrean. **Resultado de la verificación:** al volver a ejecutar con la misma semilla, `inventario_20261220.csv`, `props_sim_20261220.csv`, `bt_base.csv` y `bt_noblow.csv` salieron idénticos (mismo SHA-256 o igualdad exacta de tablas). `meta.json` cambió solo el orden de una clave, porque `NUEVAS` se arma recorriendo un `set` de Python; con `PYTHONHASHSEED=0` el orden queda fijo.

## Defectos conocidos del motor (congelados tal cual, no corregidos)
1. Recorte por paliza duplicado: los minutos L3/L10 ya incluyen palizas (prueba: sin recorte, la media coincide con lo real).
2. Dispersión insuficiente (Poisson + encogimiento): sobreconfianza en los extremos.
3. Equipo actual del jugador = último equipo en los box scores: falla con canjes recientes (Gordon figura en DEN).
4. ATL 19/12 sin minutos: excluido de minutos y tasas.
5. "Compañero Q" no distingue la importancia del compañero.
