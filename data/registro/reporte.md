# Reporte Prop Lab — 2027-01-01T21:12-03:00

_Resultados SIMULADOS a importe fijo por fila. No son apuestas reales ni recomendaciones._ Monto simulado: $10.000 por fila.

Registro: 48337 filas; estados {'liquidada': 45126, 'por_verificar': 754, 'no_jugo': 574, 'pendiente': 1883}. v2: {'liquidada': 37182, 'no_jugo': 531, 'por_verificar': 677, 'pendiente': 1883}.

| Cohorte | Ref. externa | n liq. | Acierto | Neto simulado | ROI | IC 95 % (partido) | Sin mejor día | Sin mejor partido | Brier mercado sin margen / Betano (mismas filas) | CLV n (cob.) | Fuera del denominador |
|---|---|---|---|---|---|---|---|---|---|---|---|
| v2: todas | todas | 37182 | 38.1 % | −$63.420.500 | -17.1 % | -19.1 % a -15.1 % | −$62.952.100 (sin 2026-12-27) | −$63.984.100 | 0.2013 / 0.2029 | 1231 (3.3 %) | {'no_jugo': 531, 'por_verificar': 677, 'pendiente': 1883} |
| v2: todas | estimada | 13972 | 33.4 % | −$20.545.100 | -14.7 % | -19.1 % a -10.2 % | −$21.362.800 (sin 2026-12-22) | −$21.247.200 | 0.1784 / 0.1799 | 491 (3.5 %) |  |
| v2: todas | observada | 7170 | 50.0 % | −$5.144.500 | -7.2 % | -8.0 % a -6.3 % | −$5.091.000 (sin 2026-12-27) | −$5.159.200 | 0.246 / 0.2475 | 720 (10.0 %) |  |
| v2: todas | sin referencia | 16040 | 36.8 % | −$37.730.900 | -23.5 % | -25.7 % a -21.3 % | −$37.364.200 (sin 2026-12-21) | −$37.846.900 | – / – | 20 (0.1 %) |  |
| v2: con precio justo | todas | 21142 | 39.0 % | −$25.689.600 | -12.2 % | -15.2 % a -9.1 % | −$26.330.300 (sin 2026-12-22) | −$26.364.200 | 0.2013 / 0.2029 | 1211 (5.7 %) | {'no_jugo': 298, 'por_verificar': 381, 'pendiente': 550} |
| v2: con precio justo | estimada | 13972 | 33.4 % | −$20.545.100 | -14.7 % | -19.1 % a -10.2 % | −$21.362.800 (sin 2026-12-22) | −$21.247.200 | 0.1784 / 0.1799 | 491 (3.5 %) |  |
| v2: con precio justo | observada | 7170 | 50.0 % | −$5.144.500 | -7.2 % | -8.0 % a -6.3 % | −$5.091.000 (sin 2026-12-27) | −$5.159.200 | 0.246 / 0.2475 | 720 (10.0 %) |  |
| v2: Valor | todas | 0 | – | – | – | – | – | – | – | – | {} |
| v2: Buena | todas | 17 | 70.6 % | +$50.500 | 29.7 % | -15.1 % a 66.8 % | +$30.000 (sin 2026-12-14) | +$27.800 | 0.2243 / 0.23 | 7 (41.2 %) | {'no_jugo': 2} |
| v2: Buena | observada | 17 | 70.6 % | +$50.500 | 29.7 % | -15.1 % a 66.8 % | +$30.000 (sin 2026-12-14) | +$27.800 | 0.2243 / 0.23 | 7 (41.2 %) |  |
| v2: Limpia | todas | 82 | 52.4 % | −$48.600 | -5.9 % | -23.4 % a 13.3 % | −$76.800 (sin 2026-12-19) | −$70.500 | 0.2445 / 0.2431 | 37 (45.1 %) | {'no_jugo': 1, 'pendiente': 2} |
| v2: Limpia | observada | 82 | 52.4 % | −$48.600 | -5.9 % | -23.4 % a 13.3 % | −$76.800 (sin 2026-12-19) | −$70.500 | 0.2445 / 0.2431 | 37 (45.1 %) |  |
| v2: Buena/Limpia, una por partido | todas | 40 | 52.5 % | −$22.500 | -5.6 % | -34.3 % a 22.9 % | −$38.800 (sin 2026-12-29) | −$33.700 | 0.2368 / 0.2354 | 15 (37.5 %) | {'pendiente': 1, 'no_jugo': 3} |
| v2: Buena/Limpia, una por partido | observada | 40 | 52.5 % | −$22.500 | -5.6 % | -34.3 % a 22.9 % | −$38.800 (sin 2026-12-29) | −$33.700 | 0.2368 / 0.2354 | 15 (37.5 %) |  |
| v2: una por jugador y estadística, ventaja + | todas | 471 | 51.6 % | +$131.600 | 2.8 % | -9.9 % a 16.0 % | −$8.600 (sin 2026-12-13) | −$25.200 | 0.2321 / 0.234 | 68 (14.4 %) | {'no_jugo': 7, 'por_verificar': 5, 'pendiente': 12} |
| v2: una por jugador y estadística, ventaja + | estimada | 237 | 49.4 % | +$180.900 | 7.6 % | -11.7 % a 28.6 % | +$49.900 (sin 2026-12-13) | +$49.700 | 0.2243 / 0.2286 | 11 (4.6 %) |  |
| v2: una por jugador y estadística, ventaja + | observada | 234 | 53.8 % | −$49.300 | -2.1 % | -14.1 % a 9.8 % | −$88.900 (sin 2026-12-12) | −$85.800 | 0.2401 / 0.2394 | 57 (24.4 %) |  |
| v2: extremo bajo > 0 | todas | 242 | 48.3 % | +$47.400 | 2.0 % | -13.4 % a 19.5 % | −$5.600 (sin 2026-12-13) | −$67.100 | 0.2202 / 0.2245 | 27 (11.2 %) | {'no_jugo': 6, 'por_verificar': 7, 'pendiente': 5} |
| v2: extremo bajo > 0 | estimada | 146 | 49.3 % | +$163.700 | 11.2 % | -11.2 % a 38.8 % | +$67.500 (sin 2026-12-30) | +$49.200 | 0.2 / 0.2092 | 12 (8.2 %) |  |
| v2: extremo bajo > 0 | observada | 96 | 46.9 % | −$116.300 | -12.1 % | -32.5 % a 9.7 % | −$188.000 (sin 2026-12-12) | −$144.800 | 0.251 / 0.2477 | 15 (15.6 %) |  |

Ref. externa: «observada» = 2+ casas con los dos lados; «estimada» = el lado que falta se reconstruye con un margen supuesto. La cuota de Betano es siempre la capturada al registrar; no se verificó si se podía tomar a ese precio.
