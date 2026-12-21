# Protocolo M2 · NBA experimental · congelado el 19/12/2026 antes de cualquier resultado posterior
Versión del modelo: M2-exp-1.0. Funciona en paralelo al control NBA 2.2: no cambia reglas de producción, registros del proyecto ni Prop Lab, y no genera recomendaciones ni apuestas.

## Modelo
Logística L2 con C=1 sobre logit(mercado ajustado), ajustada por separado para hitos y O/U. Mercado ajustado: en O/U, inversas normalizadas con los dos lados; en hitos, 1/c dividido por 1,08 (c≤1,40), 1,10 (≤1,60) o 1,15. Evento = jugador, estadística, partido y umbral entero del lado Más; hito N+ == Más (N−0,5); para ajustar se conserva el O/U. Se ajusta con el lado Más; al predecir, Menos = 1 − p(Más) y cada fila conserva su propia cuota.
Entrenamiento: solo fechas estrictamente anteriores al día pronosticado (base: auditoría 30/11–18/12/2026, 17 fechas). Reentrenamiento permitido solo con días ya cerrados, sin cambiar C, variables ni divisores.

## Registro
`registro/predicciones_m2.csv`: solo agregar, con cadena SHA-256 por fila. Se registra con un corte Betano verificable (archivo, hora generada, SHA-256) anterior al inicio de cada partido; las filas que llegan después del inicio se rechazan. Sin columnas de resultado. Los resultados se guardan aparte.

## Evaluación (fechas posteriores al 19/12/2026; el 19/12 es un día piloto que se informa por separado)
1. Sesgo Más vs Menos en O/U: tasa real del Más frente al mercado ajustado y frente a M2, con IC 95 % por partido.
2. Brier de M2 frente al mercado ajustado y frente a 35/65 (solo donde exista simulación base del mismo corte), con un lado por evento, diferencia observada por línea, media por partido, media bootstrap e IC 95 % (remuestreo por partido, 2.000 réplicas, semilla 20261219).
3. Cobertura: líneas ofrecidas, registradas, anuladas, sin resultado y excluidas.
4. Neto hipotético en CLP (10.000 por caso, solo escala): regla secundaria fija, sin umbral, de una línea por partido con la mayor p_m2 − 1/cuota, ambos lados; neto, rendimiento, neto sin el mejor día y días positivos. No se modifica tras ver resultados.
5. Decisión: no se declara superioridad ni se aumenta la exposición con menos de 30 fechas o 300 partidos posteriores, ni si el IC de la diferencia de Brier incluye cero.
