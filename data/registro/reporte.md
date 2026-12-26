# Reporte Prop Lab — 2026-12-25T21:39-03:00

_Resultados SIMULADOS a importe fijo por fila. No son apuestas reales ni recomendaciones._ Monto simulado: $10.000 por fila.

Registro: 36784 filas; estados {'liquidada': 34742, 'por_verificar': 586, 'no_jugo': 429, 'pendiente': 1027}. v2: {'liquidada': 26798, 'no_jugo': 386, 'por_verificar': 509, 'pendiente': 1027}.

| Cohorte | Ref. externa | n liq. | Acierto | Neto simulado | ROI | IC 95 % (partido) | Sin mejor día | Sin mejor partido | Brier mercado sin margen / Betano (mismas filas) | CLV n (cob.) | Fuera del denominador |
|---|---|---|---|---|---|---|---|---|---|---|---|
| v2: todas | todas | 26798 | 38.1 % | −$45.137.900 | -16.8 % | -19.3 % a -14.3 % | −$44.174.700 (sin 2026-12-22) | −$45.701.500 | 0.2018 / 0.2039 | 328 (1.2 %) | {'no_jugo': 386, 'por_verificar': 509, 'pendiente': 1027} |
| v2: todas | estimada | 9981 | 33.5 % | −$14.160.500 | -14.2 % | -19.9 % a -8.6 % | −$14.978.200 (sin 2026-12-22) | −$14.862.600 | 0.1786 / 0.1809 | 127 (1.3 %) |  |
| v2: todas | observada | 5202 | 50.0 % | −$3.753.600 | -7.2 % | -8.2 % a -6.1 % | −$3.648.000 (sin 2026-12-11) | −$3.757.300 | 0.2462 / 0.2482 | 193 (3.7 %) |  |
| v2: todas | sin referencia | 11615 | 36.7 % | −$27.223.800 | -23.4 % | -26.0 % a -20.7 % | −$26.857.100 (sin 2026-12-21) | −$27.339.800 | – / – | 8 (0.1 %) |  |
| v2: con precio justo | todas | 15183 | 39.1 % | −$17.914.100 | -11.8 % | -15.7 % a -8.1 % | −$18.554.800 (sin 2026-12-22) | −$18.588.700 | 0.2018 / 0.2039 | 320 (2.1 %) | {'no_jugo': 209, 'por_verificar': 274, 'pendiente': 575} |
| v2: con precio justo | estimada | 9981 | 33.5 % | −$14.160.500 | -14.2 % | -19.9 % a -8.6 % | −$14.978.200 (sin 2026-12-22) | −$14.862.600 | 0.1786 / 0.1809 | 127 (1.3 %) |  |
| v2: con precio justo | observada | 5202 | 50.0 % | −$3.753.600 | -7.2 % | -8.2 % a -6.1 % | −$3.648.000 (sin 2026-12-11) | −$3.757.300 | 0.2462 / 0.2482 | 193 (3.7 %) |  |
| v2: Valor | todas | 0 | – | – | – | – | – | – | – | – | {} |
| v2: Buena | todas | 13 | 69.2 % | +$35.600 | 27.4 % | -22.4 % a 71.7 % | +$15.100 (sin 2026-12-14) | +$12.900 | 0.2186 / 0.227 | 3 (23.1 %) | {'no_jugo': 1} |
| v2: Buena | observada | 13 | 69.2 % | +$35.600 | 27.4 % | -22.4 % a 71.7 % | +$15.100 (sin 2026-12-14) | +$12.900 | 0.2186 / 0.227 | 3 (23.1 %) |  |
| v2: Limpia | todas | 50 | 50.0 % | −$51.500 | -10.3 % | -37.3 % a 19.4 % | −$79.700 (sin 2026-12-19) | −$73.400 | 0.2523 / 0.25 | 8 (16.0 %) | {'no_jugo': 1, 'pendiente': 1} |
| v2: Limpia | observada | 50 | 50.0 % | −$51.500 | -10.3 % | -37.3 % a 19.4 % | −$79.700 (sin 2026-12-19) | −$73.400 | 0.2523 / 0.25 | 8 (16.0 %) |  |
| v2: Buena/Limpia, una por partido | todas | 28 | 50.0 % | −$28.700 | -10.2 % | -43.4 % a 23.3 % | −$43.000 (sin 2026-12-19) | −$39.900 | 0.2403 / 0.2397 | 4 (14.3 %) | {'no_jugo': 2, 'pendiente': 1} |
| v2: Buena/Limpia, una por partido | observada | 28 | 50.0 % | −$28.700 | -10.2 % | -43.4 % a 23.3 % | −$43.000 (sin 2026-12-19) | −$39.900 | 0.2403 / 0.2397 | 4 (14.3 %) |  |
| v2: una por jugador y estadística, ventaja + | todas | 332 | 51.8 % | +$169.600 | 5.1 % | -11.2 % a 23.2 % | +$29.400 (sin 2026-12-13) | +$12.800 | 0.232 / 0.2347 | 18 (5.4 %) | {'no_jugo': 6, 'por_verificar': 3, 'pendiente': 8} |
| v2: una por jugador y estadística, ventaja + | estimada | 174 | 48.9 % | +$162.400 | 9.3 % | -13.5 % a 34.9 % | +$31.400 (sin 2026-12-13) | +$31.200 | 0.2249 / 0.2302 | 3 (1.7 %) |  |
| v2: una por jugador y estadística, ventaja + | observada | 158 | 55.1 % | +$7.200 | 0.5 % | -16.2 % a 16.8 % | −$32.400 (sin 2026-12-12) | −$29.300 | 0.2398 / 0.2398 | 15 (9.5 %) |  |
| v2: extremo bajo > 0 | todas | 177 | 46.3 % | +$14.400 | 0.8 % | -19.2 % a 25.0 % | −$38.600 (sin 2026-12-13) | −$100.100 | 0.2192 / 0.2248 | 7 (4.0 %) | {'no_jugo': 4, 'por_verificar': 6} |
| v2: extremo bajo > 0 | estimada | 110 | 44.5 % | +$58.600 | 5.3 % | -21.6 % a 37.0 % | −$8.600 (sin 2026-12-13) | −$55.900 | 0.2037 / 0.213 | 3 (2.7 %) |  |
| v2: extremo bajo > 0 | observada | 67 | 49.3 % | −$44.200 | -6.6 % | -32.4 % a 20.5 % | −$115.900 (sin 2026-12-12) | −$72.700 | 0.2448 / 0.2442 | 4 (6.0 %) |  |

Ref. externa: «observada» = 2+ casas con los dos lados; «estimada» = el lado que falta se reconstruye con un margen supuesto. La cuota de Betano es siempre la capturada al registrar; no se verificó si se podía tomar a ese precio.
