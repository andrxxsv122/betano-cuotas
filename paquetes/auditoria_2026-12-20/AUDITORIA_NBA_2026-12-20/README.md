# AUDITORIA_NBA_2026-12-20

Carpeta independiente con la auditoría del sistema NBA pedida el 20/12/2026 (19:07 y 19:17 CL). **No modifica ningún modelo, instrucción, filtro, umbral, metodología ni Prop Lab NBA.** No contiene apuestas.

## Contenido
| Archivo | Qué es |
|---|---|
| `01_auditoria_completa.md` | Auditoría (9 puntos), con conclusiones demostradas separadas de hipótesis |
| `02_versiones_v13.md` | Por qué hay varias "v1.3" y cuál se usó cada día comprobable |
| `03_M2_archivos_faltantes.md` | Archivos exactos de M2 que faltan y cómo recuperarlos |
| `04_cobertura_777.md` | Jugadores únicos y umbrales 70–90 % de las 777 líneas |
| `05_validacion_prospectiva_propuesta.md` | Propuesta (no activa) para comparar mercado, motor actual, motor sin recorte por paliza y M2 |
| `motor_congelado/` | Código byte a byte del motor del 20/12 y de la auditoría, parámetros, semillas, dependencias, insumos y receta de reproducción (`PARAMETROS_Y_REPRODUCCION.md`) |
| `datos/` | Inventario Betano 20/12 (15.170 selecciones), props simulados (6.128 filas), filtros en cascada, 777 líneas, top 30, box scores usados, `meta.json` |
| `backtest/` | 75.937 líneas (75.679 con resultado y simulación) del 30/11 al 18/12, con motor actual y sin recorte por paliza (dos partes por tamaño), y salidas de `eval.py` |
| `MANIFIESTO.csv` | SHA-256 y tamaño de cada archivo |

## Limitaciones metodológicas
1. El motor auditado es la reimplementación del 20/12 (`NBA-v1.3-rep-20261220`), no el motor validado el 05/12 ni los del 18 y 19/12, cuyo código no está en el proyecto.
2. Backtest: solo jugadores que jugaron; sin lesiones históricas (las alarmas no se pueden probar); último corte anterior al inicio, que puede ser horas antes del partido; varias líneas por jugador y partido están correlacionadas (los intervalos se calculan por partido para atenuarlo); 16 fechas y 83 partidos.
3. Los resultados del backtest y el entrenamiento de M2 comparten período (30/11–18/12): no hay validación independiente de M2.
4. Lesiones del 20/12: copia ESPN de las 14:33 CL; el PDF oficial de las 16:45 ET no se pudo leer.
5. ATL 19/12 cargado sin minutos; equipo del jugador desactualizado tras canjes (Gordon).
6. Los cortes de Betano no están copiados aquí: se reproducen desde el repositorio `andrxxsv122/betano-cuotas` (commit `09eb92da…`). Si el repo cambia o se borra, esa parte deja de ser reproducible.
7. Las comparaciones con jornadas anteriores se basan en los registros del proyecto, algunos parciales (boletos sin stake, cierres sin box score).
8. `meta.json` puede cambiar de orden de claves entre corridas si no se fija `PYTHONHASHSEED=0`; el contenido no cambia.
