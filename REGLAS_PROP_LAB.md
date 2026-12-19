# Prop Lab NBA — reglas congeladas v2 (desde el 11/12/2026)

Estas reglas quedan **fijas**. Solo cuentan como prueba los resultados de las filas registradas con
`reglas = v2-2026-12-11` en `data/registro/props.csv` (en `resumen.json`, el bloque `v2_fuera_de_muestra`).
Lo anterior al 11/12 sirvió para diseñar las reglas y no sirve para probarlas.
Para cambiar una regla hay que crear una versión nueva (v3) con fecha y volver a contar desde cero.
No se agregan grupos nuevos mirando resultados.

## Precio justo
- Referencia: The Odds API. Se piden por nombre hasta 10 casas, que cuestan lo mismo que una región:
  FanDuel, DraftKings, BetMGM, BetRivers, Bovada, BetOnline, MyBookie, Caesars, Pinnacle y LowVig.
  Pinnacle pesa 3 veces y LowVig 2 veces en el promedio cuando publican la prop.
- Margen: **método de potencia** (`scripts/precio.py`). Cuando la casa publica solo el "más", el "menos"
  se reconstruye con el margen de esa casa (mínimo 8 %) y se aplica el mismo método. Desde el 11/12 se
  reemplazó el proporcional, que inflaba las escaleras de cuota alta (z = −4 en el registro).
- **Extremo bajo** = la probabilidad de la casa más pesimista para ese lado (`prob_baja`, `puntos_bajo`).

## Categorías
| Categoría | Puntos de ventaja | Casas | Alarmas | Stake |
|---|---|---|---|---|
| Valor | 6+ con el promedio **y** 6+ con el extremo bajo | 3+ (2+ con los dos lados) | ninguna | hasta 1 u |
| Buena (en prueba) | 2 a 6 (promedio) | 3+ (2+ con los dos lados) | ninguna | solo simple, hasta 0,5 u |
| Limpia (en prueba) | más de 0 y menos de 2 (promedio) | 3+ (2+ con los dos lados) | ninguna | solo simple, hasta 0,25 u |

Alarmas: racha L10 en contra, pocas casas, precio estimado (menos de 2 casas con los dos lados), pocos
minutos, en reporte de lesiones, posible cambio de rol, mercado caro en Betano (historial) y sin jugar 7+ días.

## Cómo se mide
- Stake plano de 1 u por fila; las de un mismo jugador cuentan una vez en "una por jugador", y "Buena"/"Limpia"
  cuentan una por partido en `buena_limpia_una_por_partido` (props del mismo partido están correlacionadas).
- **CLV:** la corrida de cierre (`.github/workflows/prop_lab_cierre.yml`, cerca del inicio) guarda
  `cuota_cierre`, `prob_cierre` y `clv` = prob. justa de cierre − prob. implícita de la cuota registrada (en
  puntos). Si el CLV medio de "Buena"/"Limpia" no es positivo, la ventaja no es real aunque se gane plata.
- Muestra mínima para concluir: ~200 props por grupo (para ver un ROI de +5 % con seguridad hacen falta ~1.400).
- La cuota registrada es la de la corrida de las 16:45; no se sabe si Betano la acepta al mismo precio ni con qué límite.

## Medición e ingeniería desde el 19/12/2026 (las reglas de arriba NO cambian)
- Fuente única: `scripts/reglas.py` (alarmas, clase y texto del juez). Motor, registro, panel y debates leen de ahí; el registro aborta si su clase difiere de la del motor.
- Liquidación con estados: `pendiente`, `por_verificar` (partido en ESPN sin fila del jugador: **no se anula**), `no_jugo` (devolución), `empate` (devolución), `fallo_datos`, `liquidada`. Las filas antiguas no se reescriben: su estado se deriva en `scripts/estados.py`.
- Reporte diario (`scripts/reporte_diario.py`): denominadores, referencia externa observada (2+ casas con los dos lados) vs estimada, neto simulado en CLP, sensibilidad al mejor día y partido, IC 95 % agrupado por partido. Son agregaciones de grupos ya existentes, no grupos nuevos para decidir.
