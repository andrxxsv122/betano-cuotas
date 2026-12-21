# Protocolo NBA EXP 2 · piloto experimental · congelado el 21/12/2026 antes de cualquier fecha inédita

Versión: `EXP2-piloto-1.0`. Exclusivamente experimental: no genera recomendaciones, apuestas ni importes, y no cambia
el motor de producción NBA v1.3, el control 2.2, M2 ni Prop Lab.

## Origen
Variante `duo` del paquete `NBA_EXP_2_contexto.zip` (SHA-256 `33f2c207…772e`), script `contexto.py`. En el piloto
retrospectivo (08–18/12/2026) el dúo se eligió **después** de ver los resultados y se volvió a probar en las mismas
fechas, así que ese resultado no es evidencia de mejora. Este protocolo solo fija cómo se valida en fechas nuevas.

## Modelo (sin cambios respecto de `contexto.py`)
- p(Más) = expit( logit(p_M2 del lado Más) + X·w ), sin intercepto; Menos = 1 − p(Más). Cada fila conserva su cuota.
- Rasgos: `rol` = titularidades últimos 3 − últimos 10 partidos con minutos > 0; `cercania` = 1 si en los últimos
  10 partidos jugados hubo 2+ valores en {umbral−1, umbral}. Solo partidos con fecha anterior al día pronosticado.
- X = (rasgo − media) / max(desvío, 0,01), recortado a ±3. w con log-pérdida + 100·‖w‖², L-BFGS-B.
- Elegible: 6+ partidos con minutos > 0 y último equipo igual a uno de los del partido. Sin elegibilidad no hay fila.
- Evento = jugador, estadística, partido y umbral entero del lado Más; hito N+ = Más (N−0,5); se toma el O/U si existe.
- **Pesos, medias y desvíos congelados** en `modelo_exp2_congelado.json`, ajustados una sola vez con las 9 fechas del
  piloto (todas anteriores al 19/12/2026). No se reajustan durante la validación.

## Entradas permitidas
Precios de Betano del corte (copia propia con huella), p de M2-exp-1.0 calculada con su código congelado sobre el
mismo corte, y box scores de ESPN (copia propia anterior al corte). Prohibido: predicciones, probabilidades, clases,
alarmas, filtros, registros o resultados derivados de Prop Lab.

## Registro
`registros/exp2/predicciones_exp2.csv`: solo agregar, cadena SHA-256 por fila, ID único, corte y registro anteriores
al inicio, huellas del protocolo, del código, del modelo, del corte y de los box scores. Sin columnas de resultado.
Las liquidaciones van aparte en `liquidaciones/exp2/`. Nada se reconstruye después del inicio.

## Validación prospectiva (definida antes de ver datos)
1. Población: líneas registradas a la vez por M2 y EXP 2 en el mismo corte, separando `comun_1645` y `analisis`.
2. Primaria: Brier de EXP 2 frente a M2 (un lado por evento), diferencia media por partido, bootstrap por partido
   (2.000 réplicas, semilla 20261219) e IC 95 %; por fecha y por tipo (hito / O/U).
3. Secundarias: calibración por rango; efecto separado de cada rasgo (casos con cercania = 1 y con |rol| > 0);
   comparación con el mercado ajustado; cobertura (eventos excluidos por elegibilidad o nombre).
4. Decisión: sin superioridad declarada con menos de 30 fechas y 300 partidos, ni si el IC incluye cero.
   Ningún resultado habilita apuestas ni aumenta exposición.

## Dependencia de entorno
Python 3.13 · numpy 2.5.3 · pandas 3.0.5 · scipy 1.18.1 · scikit-learn 1.9.1 (M2).
