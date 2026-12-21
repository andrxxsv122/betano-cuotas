# Prueba fuera de muestra de modelos de probabilidad NBA (19/12/2026)
Solo investigación. No hay apuestas. Los montos son hipotéticos (10.000 CLP por caso, solo escala). Copia aislada: no toca proyectos, repositorios, tareas ni Prop Lab.

## Datos
`datos/auditoria_historica_lineas.csv`: la reconstrucción de la prueba 2.2 (cortes Betano anteriores al inicio, box scores con fecha anterior al partido, 30/11–18/12, 103 partidos). No incluye nada del 19/12 (el script lo verifica con assert).

## Diseño (fijado antes de correr)
- Filas válidas: el jugador jugó, hay resultado y la línea no es NO ESTIMABLE. Se excluyeron 3.197 anuladas y 254 no estimables.
- Equivalencias: un hito N+ y el Más (N−0,5) del mismo evento se cuentan una vez (se conserva el O/U). Se eliminaron 9.984.
- Error con un solo lado: hitos y O/U Más (64.667 filas en total; 40.645 en las fechas de prueba).
- Fechas: entrenamiento inicial con 30/11, 01/12, 02/12, 04/12, 05/12, 06/12 y 07/12; pronóstico día por día del 08/12 al 18/12 (10 fechas), reentrenando solo con días anteriores (assert por día).
- Modelos: M0 mercado ajustado; M1 35 % sim base + 65 % mercado; M2 logística L2 (C=1, sin ajuste) sobre logit(mercado); M3 = M2 + (sim base − mercado). M2 y M3 se ajustan por separado para hitos y O/U.
- Regla exploratoria de precio, igual para todos (no es conservadora): p central − 1/cuota ≥ 0,06; máximo una línea por jugador y partido (la de mayor diferencia, elegida antes de ver resultados); ambos lados, con Menos = 1 − p(Más).

## Salidas
`salidas/`: resumen.json, predicciones_fuera_de_muestra.csv, brier_por_dia.csv, calibracion_por_tramo.csv, coeficientes_por_dia.csv, regla_precio_resumen.csv, regla_precio_por_dia.csv y casos_precio_*.csv.
Para reproducir: `python3 calibracion_walkforward.py` (semilla 20261219 para el bootstrap por partido).

## Alarmas que se pueden reproducir
Cercanía (2+ casos a ≤1 del umbral en L10; exenta en O/U 0,5 y hito 1+), NO ESTIMABLE (ceros sin previa) y ausencias por proxy (dato previo al corte; supuesto informado).
No se pueden reproducir: jugadores en duda (Questionable/Doubtful), debuts, vueltas de lesión, titulares ni bloqueos manuales.

## Limitaciones
63 partidos fuera de muestra con líneas muy correlacionadas dentro de cada partido; sin lesiones oficiales; la hora de corte varía entre 2,8 y 644 minutos antes del inicio; el margen del mercado ajustado usa divisores fijos de la v1.3; los pesos 35/65 de M1 se fijaron con datos del 30/11–04/12, que caen dentro del entrenamiento y no de la prueba. Ningún resultado valida apostar ni aumentar la exposición.

## Corrección y control v1.1 (19:40)
- **Búsqueda de precio (verificado por código):** incluyó ambos lados de los O/U. Menos usa su propia cuota y p = 1 − p(Más). Filas en la búsqueda: hito Más 37.193, O/U Más 9.726 y O/U Menos 9.726. El resultado de la regla principal no cambia; las predicciones son idénticas (hash 8313022455f205cb).
- **Hito equivalente:** para medir el error se conserva solo el O/U del evento. En la búsqueda de precio se mantienen el hito (6.274 filas) y el O/U, cada uno con su propia cuota y con la misma p del evento.
- **Error de interpretación corregido:** en los O/U, el mercado ajustado está normalizado con ambos lados (los 9.726 eventos los tienen; la suma de los ajustados es 1). Ahí no hay divisor fijo, que solo se aplica a los hitos. Lo que corrige M2 en los O/U es un sesgo a favor del Más que persiste después de normalizar, no un margen fijo.
- **Diferencias de Brier:** `diferencias_brier_detalle.csv` separa la diferencia observada por línea, la media observada por partido (la que antes se rotuló "dif"), la media bootstrap y el IC 95 %.
- **Prueba secundaria exploratoria, sin umbral:** una línea por partido y método (la mayor p − 1/cuota) entre las mismas líneas sin alarmas reproducibles, con ambos lados y sin filtrar por resultado. Archivos `secundaria_sin_umbral_*.csv`. No es una recomendación.
- `calibracion_walkforward_v1.py` es el script original y se conserva por trazabilidad. Control completo: `salidas/control_1940.json`.
