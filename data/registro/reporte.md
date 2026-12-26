# Reporte Prop Lab — 2026-12-26T17:08-03:00

_Resultados SIMULADOS a importe fijo por fila. No son apuestas reales ni recomendaciones._ Monto simulado: $10.000 por fila.

Registro: 37833 filas; estados {'liquidada': 35769, 'por_verificar': 586, 'no_jugo': 429, 'pendiente': 1049}. v2: {'liquidada': 27825, 'no_jugo': 386, 'por_verificar': 509, 'pendiente': 1049}.

| Cohorte | Ref. externa | n liq. | Acierto | Neto simulado | ROI | IC 95 % (partido) | Sin mejor día | Sin mejor partido | Brier mercado sin margen / Betano (mismas filas) | CLV n (cob.) | Fuera del denominador |
|---|---|---|---|---|---|---|---|---|---|---|---|
| v2: todas | todas | 27825 | 38.1 % | −$47.080.500 | -16.9 % | -19.4 % a -14.5 % | −$46.117.300 (sin 2026-12-22) | −$47.644.100 | 0.2016 / 0.2037 | 356 (1.3 %) | {'no_jugo': 386, 'por_verificar': 509, 'pendiente': 1049} |
| v2: todas | estimada | 10365 | 33.4 % | −$14.992.600 | -14.5 % | -19.9 % a -9.2 % | −$15.810.300 (sin 2026-12-22) | −$15.694.700 | 0.1785 / 0.1807 | 131 (1.3 %) |  |
| v2: todas | observada | 5393 | 50.0 % | −$3.908.400 | -7.2 % | -8.3 % a -6.2 % | −$3.802.800 (sin 2026-12-11) | −$3.912.100 | 0.2461 / 0.2481 | 217 (4.0 %) |  |
| v2: todas | sin referencia | 12067 | 36.8 % | −$28.179.500 | -23.4 % | -26.0 % a -20.7 % | −$27.812.800 (sin 2026-12-21) | −$28.295.500 | – / – | 8 (0.1 %) |  |
| v2: con precio justo | todas | 15758 | 39.1 % | −$18.901.000 | -12.0 % | -15.8 % a -8.5 % | −$19.541.700 (sin 2026-12-22) | −$19.575.600 | 0.2016 / 0.2037 | 348 (2.2 %) | {'no_jugo': 209, 'por_verificar': 274, 'pendiente': 562} |
| v2: con precio justo | estimada | 10365 | 33.4 % | −$14.992.600 | -14.5 % | -19.9 % a -9.2 % | −$15.810.300 (sin 2026-12-22) | −$15.694.700 | 0.1785 / 0.1807 | 131 (1.3 %) |  |
| v2: con precio justo | observada | 5393 | 50.0 % | −$3.908.400 | -7.2 % | -8.3 % a -6.2 % | −$3.802.800 (sin 2026-12-11) | −$3.912.100 | 0.2461 / 0.2481 | 217 (4.0 %) |  |
| v2: Valor | todas | 0 | – | – | – | – | – | – | – | – | {} |
| v2: Buena | todas | 13 | 69.2 % | +$35.600 | 27.4 % | -22.4 % a 71.7 % | +$15.100 (sin 2026-12-14) | +$12.900 | 0.2186 / 0.227 | 3 (23.1 %) | {'no_jugo': 1, 'pendiente': 1} |
| v2: Buena | observada | 13 | 69.2 % | +$35.600 | 27.4 % | -22.4 % a 71.7 % | +$15.100 (sin 2026-12-14) | +$12.900 | 0.2186 / 0.227 | 3 (23.1 %) |  |
| v2: Limpia | todas | 51 | 51.0 % | −$42.000 | -8.2 % | -35.6 % a 21.6 % | −$70.200 (sin 2026-12-19) | −$63.900 | 0.2519 / 0.2498 | 9 (17.6 %) | {'no_jugo': 1, 'pendiente': 4} |
| v2: Limpia | observada | 51 | 51.0 % | −$42.000 | -8.2 % | -35.6 % a 21.6 % | −$70.200 (sin 2026-12-19) | −$63.900 | 0.2519 / 0.2498 | 9 (17.6 %) |  |
| v2: Buena/Limpia, una por partido | todas | 29 | 51.7 % | −$19.200 | -6.6 % | -39.2 % a 24.7 % | −$33.500 (sin 2026-12-19) | −$30.400 | 0.24 / 0.2396 | 5 (17.2 %) | {'pendiente': 2, 'no_jugo': 2} |
| v2: Buena/Limpia, una por partido | observada | 29 | 51.7 % | −$19.200 | -6.6 % | -39.2 % a 24.7 % | −$33.500 (sin 2026-12-19) | −$30.400 | 0.24 / 0.2396 | 5 (17.2 %) |  |
| v2: una por jugador y estadística, ventaja + | todas | 340 | 52.1 % | +$177.900 | 5.2 % | -10.6 % a 22.6 % | +$37.700 (sin 2026-12-13) | +$21.100 | 0.2316 / 0.2343 | 19 (5.6 %) | {'no_jugo': 6, 'por_verificar': 3, 'pendiente': 10} |
| v2: una por jugador y estadística, ventaja + | estimada | 178 | 48.9 % | +$154.400 | 8.7 % | -13.5 % a 34.3 % | +$23.400 (sin 2026-12-13) | +$23.200 | 0.2242 / 0.2294 | 3 (1.7 %) |  |
| v2: una por jugador y estadística, ventaja + | observada | 162 | 55.6 % | +$23.500 | 1.5 % | -14.9 % a 17.1 % | −$16.100 (sin 2026-12-12) | −$13.000 | 0.2398 / 0.2398 | 16 (9.9 %) |  |
| v2: extremo bajo > 0 | todas | 177 | 46.3 % | +$14.400 | 0.8 % | -19.2 % a 25.0 % | −$38.600 (sin 2026-12-13) | −$100.100 | 0.2192 / 0.2248 | 7 (4.0 %) | {'no_jugo': 4, 'por_verificar': 6, 'pendiente': 1} |
| v2: extremo bajo > 0 | estimada | 110 | 44.5 % | +$58.600 | 5.3 % | -21.6 % a 37.0 % | −$8.600 (sin 2026-12-13) | −$55.900 | 0.2037 / 0.213 | 3 (2.7 %) |  |
| v2: extremo bajo > 0 | observada | 67 | 49.3 % | −$44.200 | -6.6 % | -32.4 % a 20.5 % | −$115.900 (sin 2026-12-12) | −$72.700 | 0.2448 / 0.2442 | 4 (6.0 %) |  |

Ref. externa: «observada» = 2+ casas con los dos lados; «estimada» = el lado que falta se reconstruye con un margen supuesto. La cuota de Betano es siempre la capturada al registrar; no se verificó si se podía tomar a ese precio.
