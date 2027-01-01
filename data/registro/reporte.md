# Reporte Prop Lab — 2026-12-31T22:42-03:00

_Resultados SIMULADOS a importe fijo por fila. No son apuestas reales ni recomendaciones._ Monto simulado: $10.000 por fila.

Registro: 46454 filas; estados {'liquidada': 42906, 'por_verificar': 714, 'no_jugo': 489, 'pendiente': 2345}. v2: {'liquidada': 34962, 'no_jugo': 446, 'por_verificar': 637, 'pendiente': 2345}.

| Cohorte | Ref. externa | n liq. | Acierto | Neto simulado | ROI | IC 95 % (partido) | Sin mejor día | Sin mejor partido | Brier mercado sin margen / Betano (mismas filas) | CLV n (cob.) | Fuera del denominador |
|---|---|---|---|---|---|---|---|---|---|---|---|
| v2: todas | todas | 34962 | 38.0 % | −$59.581.000 | -17.0 % | -19.1 % a -14.9 % | −$59.112.600 (sin 2026-12-27) | −$60.144.600 | 0.2015 / 0.2032 | 1051 (3.0 %) | {'no_jugo': 446, 'por_verificar': 637, 'pendiente': 2345} |
| v2: todas | estimada | 13138 | 33.4 % | −$18.739.800 | -14.3 % | -18.6 % a -9.8 % | −$19.557.500 (sin 2026-12-22) | −$19.441.900 | 0.1787 / 0.1804 | 424 (3.2 %) |  |
| v2: todas | observada | 6732 | 50.0 % | −$4.783.700 | -7.1 % | -8.0 % a -6.2 % | −$4.730.200 (sin 2026-12-27) | −$4.798.400 | 0.2461 / 0.2478 | 614 (9.1 %) |  |
| v2: todas | sin referencia | 15092 | 36.6 % | −$36.057.500 | -23.9 % | -26.2 % a -21.6 % | −$35.690.800 (sin 2026-12-21) | −$36.173.500 | – / – | 13 (0.1 %) |  |
| v2: con precio justo | todas | 19870 | 39.0 % | −$23.523.500 | -11.8 % | -14.8 % a -8.8 % | −$24.164.200 (sin 2026-12-22) | −$24.198.100 | 0.2015 / 0.2032 | 1038 (5.2 %) | {'no_jugo': 248, 'por_verificar': 355, 'pendiente': 1348} |
| v2: con precio justo | estimada | 13138 | 33.4 % | −$18.739.800 | -14.3 % | -18.6 % a -9.8 % | −$19.557.500 (sin 2026-12-22) | −$19.441.900 | 0.1787 / 0.1804 | 424 (3.2 %) |  |
| v2: con precio justo | observada | 6732 | 50.0 % | −$4.783.700 | -7.1 % | -8.0 % a -6.2 % | −$4.730.200 (sin 2026-12-27) | −$4.798.400 | 0.2461 / 0.2478 | 614 (9.1 %) |  |
| v2: Valor | todas | 0 | – | – | – | – | – | – | – | – | {} |
| v2: Buena | todas | 17 | 70.6 % | +$50.500 | 29.7 % | -15.1 % a 66.8 % | +$30.000 (sin 2026-12-14) | +$27.800 | 0.2243 / 0.23 | 7 (41.2 %) | {'no_jugo': 1, 'pendiente': 1} |
| v2: Buena | observada | 17 | 70.6 % | +$50.500 | 29.7 % | -15.1 % a 66.8 % | +$30.000 (sin 2026-12-14) | +$27.800 | 0.2243 / 0.23 | 7 (41.2 %) |  |
| v2: Limpia | todas | 72 | 50.0 % | −$72.900 | -10.1 % | -30.0 % a 12.8 % | −$101.100 (sin 2026-12-19) | −$94.800 | 0.2481 / 0.2465 | 30 (41.7 %) | {'no_jugo': 1, 'pendiente': 10} |
| v2: Limpia | observada | 72 | 50.0 % | −$72.900 | -10.1 % | -30.0 % a 12.8 % | −$101.100 (sin 2026-12-19) | −$94.800 | 0.2481 / 0.2465 | 30 (41.7 %) |  |
| v2: Buena/Limpia, una por partido | todas | 36 | 52.8 % | −$16.000 | -4.4 % | -35.3 % a 25.9 % | −$32.300 (sin 2026-12-29) | −$27.200 | 0.2379 / 0.2368 | 12 (33.3 %) | {'pendiente': 5, 'no_jugo': 2} |
| v2: Buena/Limpia, una por partido | observada | 36 | 52.8 % | −$16.000 | -4.4 % | -35.3 % a 25.9 % | −$32.300 (sin 2026-12-29) | −$27.200 | 0.2379 / 0.2368 | 12 (33.3 %) |  |
| v2: una por jugador y estadística, ventaja + | todas | 436 | 51.8 % | +$180.900 | 4.1 % | -9.1 % a 18.7 % | +$40.700 (sin 2026-12-13) | +$24.100 | 0.2319 / 0.2342 | 56 (12.8 %) | {'no_jugo': 6, 'por_verificar': 5, 'pendiente': 36} |
| v2: una por jugador y estadística, ventaja + | estimada | 223 | 49.3 % | +$200.100 | 9.0 % | -10.9 % a 31.3 % | +$69.100 (sin 2026-12-13) | +$68.900 | 0.2243 / 0.2291 | 8 (3.6 %) |  |
| v2: una por jugador y estadística, ventaja + | observada | 213 | 54.5 % | −$19.200 | -0.9 % | -13.8 % a 11.3 % | −$58.800 (sin 2026-12-12) | −$55.700 | 0.2399 / 0.2395 | 48 (22.5 %) |  |
| v2: extremo bajo > 0 | todas | 225 | 48.9 % | +$101.700 | 4.5 % | -12.6 % a 22.4 % | +$48.700 (sin 2026-12-13) | −$12.800 | 0.2203 / 0.2255 | 21 (9.3 %) | {'no_jugo': 4, 'por_verificar': 7, 'pendiente': 19} |
| v2: extremo bajo > 0 | estimada | 141 | 49.6 % | +$179.200 | 12.7 % | -11.0 % a 39.1 % | +$83.000 (sin 2026-12-30) | +$64.700 | 0.2012 / 0.2112 | 10 (7.1 %) |  |
| v2: extremo bajo > 0 | observada | 84 | 47.6 % | −$77.500 | -9.2 % | -31.6 % a 13.6 % | −$149.200 (sin 2026-12-12) | −$106.000 | 0.2523 / 0.2495 | 11 (13.1 %) |  |

Ref. externa: «observada» = 2+ casas con los dos lados; «estimada» = el lado que falta se reconstruye con un margen supuesto. La cuota de Betano es siempre la capturada al registrar; no se verificó si se podía tomar a ese precio.
