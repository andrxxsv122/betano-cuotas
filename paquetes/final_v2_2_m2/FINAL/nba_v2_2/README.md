# NBA · control 2.2 · versión v2_2 (19/12/2026)
Solo análisis. No hay apuestas ni recomendación. No usa resultados del 19/12. Originales (`/home/claude/nba`, ZIP anterior), Prop Lab y repositorios sin cambios.

## Cambios respecto de la prueba anterior
1. **Sin exenciones por nombre** (control 2.2 §2). La prueba del 19/12 eximía a Jokic y Murray de la alarma de equipo (`JOKMUR` en `alarms2.py`/`strict.py` y en el `alarms.py` original). `alarmas_v2_2.py` la elimina: la alarma de equipo se aplica a todo jugador del equipo afectado que no esté ya en estado crítico. 89 líneas pasan de limpia a importante (Jokic 46, Murray 43) → pendientes. Los nombres que quedan en el código son ESTADOS de entrada (reporte oficial 16:30 ET y bloqueos manuales documentados de Anderson y Sexton), nunca excepciones que levanten alarmas.
2. **CSV de oferta completa** (§1): 8.459 filas con ID, fuente, hora de corte, versión, datos disponibles, estado de alarma y causas, revisión, p central y adversa, equilibrio, ventaja conservadora, ventaja máxima posible con la fórmula y decisión. Incluye 4.946 filas no modeladas (mercados sin box score y mercados de equipo). `evento_equivalente` une hito N+ y Más (N−0,5) sin perder cuotas (380 eventos con dos cuotas).
3. **Comparación histórica**: comprobado por código que `backtest.py`, `evaluar.py` y `retorno.py` no tenían exención por nombre. Filtros y retornos no cambian (hash de `retornos_listas` idéntico: 307e9fd1…). La base histórica de referencia queda igual.

## Contenido
- `codigo_19-12/`: `test.py` (modelo base/nuevo, semilla 20261219, 20.000 iteraciones), `test2.py` (separa comparables y suavizado), `alarmas_v2_2.py`, `ejecutar_v2_2.py`, `lineas.csv`, `E_base.pkl`/`E_new.pkl` (salidas crudas de simulación).
- `codigo_historico/`: `inventario.py`, `nba_modelo.py`, `backtest.py`, `evaluar.py`, `retorno.py`.
- `auditoria/`: `oferta_completa_19-12_v2_2.csv`, `conteos_19-12_v2_2.csv`, `lineas_afectadas_jokic_murray.csv`, `auditoria_historica_lineas.csv` (93.557 líneas), `retornos_listas_clp_historico.csv` (10.000 CLP hipotéticos por línea, solo escala), `resumen_comparacion.json`, `brier_por_fecha.csv`, `recuentos_por_fecha.csv`, `cortes_elegidos.csv`, `inventario_capturas.csv`.
- `comprobaciones/`: `comprobar_sin_exenciones.py` y su salida (5 de 5 OK).

## Reproducir
19/12: `cd codigo_19-12 && python3 ejecutar_v2_2.py` (usa los .pkl). Para regenerar los .pkl: `python3 test.py` (requiere el CSV de box scores de la rama prop-lab y `data/ultimo_nba.json` del corte de las 18:40).
Histórico: ver README anterior; `python3 codigo_historico/retorno.py` reproduce los retornos desde `auditoria_historica_lineas.csv` (ruta interna a ajustar).
Comprobaciones: `python3 comprobaciones/comprobar_sin_exenciones.py` (código de salida 0 = todas pasan).

## Limitaciones
- 19/12: reporte final de lesiones no verificado (último leído: 16:30 ET); cuotas de las 18:40, no vigentes; lectura documental del control 1 incompleta (LEER_PRIMERO, banca §0, metodología multidisciplinaria). Ninguna línea está verificada a fondo con ficha completa → VALOR NO DEMOSTRADO para todas.
- Análisis del evento para 0,5/1+ (§3) no hecho línea por línea: la exención de cercanía no aprueba nada.
- Ajuste de rol (§2): los comparables (3 u 8) son un escenario, no validación; no se probaron escenarios de rotación favorables/adversos por jugador ni partidos comparables fuera de los últimos 15 (ese defecto afecta a Sexton, que queda bloqueado).
- Histórico: sin lesiones oficiales ni titulares; ausencias por proxy; 17 fechas, 103 partidos (Toronto–Charlotte 07/12 excluido por no leer su hándicap/total); reconstrucciones, no predicciones guardadas. Ninguna variante demuestra superioridad sobre el mercado.
- Rutas absolutas del entorno original (`/home/claude/...`): ajustar al reutilizar.
