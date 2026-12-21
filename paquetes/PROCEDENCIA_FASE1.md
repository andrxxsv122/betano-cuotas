# Procedencia del paquete Fase 1 (`paquetes/fase1_m2/`)

- Recibido el 21/12/2026 a las 14:13 (Chile) como `Fase1_Claude.zip`, anunciado como `NBA_Fase1_M2.zip`.
  SHA-256 `97eeb0c459073accbc7fe4fc71c5116628ba2a47fc06e164dfc512840d60a424`, 10 archivos. No traía manifiesto:
  `MANIFIESTO_GENERADO_2026-12-21.csv` se generó al recibirlo y lo comprueba `herramientas/verificar.py`.
- Contenido: insumos de `preparar2.py` (`corrida/predicciones.csv`: 50.396 líneas de la corrida histórica con cortes de
  Betano y rasgos; `datos/cierre.csv`: resultados y comparadores m05/m20), copia del walk-forward v1.1 de M2 y de su
  protocolo (idénticas byte a byte a las de `final_v2_2_m2`), `comparar.py` y sus salidas (`informe.txt`, `fechas.csv`,
  `sesgo.csv`, `LEER_FASE1.md`).

## Verificación independiente (`tests/test_fase1.py`, 13/13)
| Control | Resultado |
|---|---|
| `preparar2.py` con estos insumos | Reproduce `base.csv` byte a byte (SHA-256 `c9ae9a39…0ffb`, 28.972 filas, 46 partidos) |
| `comparar.py` | Reproduce `fechas.csv` y `sesgo.csv` byte a byte; `informe.txt` idéntico salvo la representación del tipo de índice de pandas (`str` frente a `object`, por versión) |
| p M2 del piloto | Las 9.278 de `prueba.csv` son idénticas a las de `base.csv` y al walk-forward v1.1 |
| Recálculo de M2 con el código congelado | 28.940/28.972 idénticas (≤ 1e-12). **32 filas del 15/12 difieren** (CLE–SAS y POR–DEN, todas O/U, máx. 0,0044) |
| Causa de las 32 | El walk-forward de M2 usó el corte de Betano de las 20:13 y la corrida de Fase 1 el de las 20:05; cambió el precio del lado Menos y por eso el mercado ajustado. El cruce de `preparar2.py` une por la cuota del Más, que no cambió. Ambos cortes son anteriores al inicio (22:00): no es fuga, es una mezcla de cortes |
| Efecto en el piloto | Las 32 están en `prueba.csv`. Brier de M2 en el piloto: 0,180932 con los valores heredados, 0,180929 recalculándolas. **El piloto no se modificó** |
| Fuga temporal | Cada fecha entrena M2 solo con fechas anteriores; todos los cortes son anteriores al inicio; `antes` = fecha en todas las filas; `cerca_codigo` se reconstruye en 28.972/28.972 filas solo con partidos anteriores; el generador del entrenamiento (`backtest.py`) filtra box scores con fecha < día y lo comprueba con `assert` |
| Etiquetas | `valor` y `y` coinciden con el box score del partido en todas las filas |

## Límites
- Las banderas `noest_*` y `ausentes_proxy` del entrenamiento se calculan con datos anteriores al día según el código,
  pero no se volvió a ejecutar `backtest.py` (requiere `work/cortes_elegidos.csv`, que no está en ningún paquete).
- El entrenamiento solo incluye líneas de jugadores que jugaron (`jugo`). Es selección por anulación, igual que la
  liquidación, no un rasgo predictivo.
- La simulación (`sim`) de la corrida de Fase 1 no se reprodujo; NBA EXP 2 (`duo`) no la usa.
