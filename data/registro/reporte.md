# Reporte Prop Lab — 2026-12-22T00:59-03:00

_Resultados SIMULADOS a importe fijo por fila. No son apuestas reales ni recomendaciones._ Monto simulado: $10.000 por fila.

Registro: 32711 filas; estados {'liquidada': 30830, 'por_verificar': 503, 'no_jugo': 429, 'pendiente': 949}. v2: {'liquidada': 22886, 'no_jugo': 386, 'por_verificar': 426, 'pendiente': 949}.

| Cohorte | Ref. externa | n liq. | Acierto | Neto simulado | ROI | IC 95 % (partido) | Sin mejor día | Sin mejor partido | Brier mercado sin margen / Betano (mismas filas) | CLV n (cob.) | Fuera del denominador |
|---|---|---|---|---|---|---|---|---|---|---|---|
| v2: todas | todas | 22886 | 38.0 % | −$39.695.900 | -17.3 % | -20.1 % a -14.7 % | −$38.593.000 (sin 2026-12-11) | −$40.259.500 | 0.2009 / 0.203 | 173 (0.8 %) | {'no_jugo': 386, 'por_verificar': 426, 'pendiente': 949} |
| v2: todas | estimada | 8563 | 33.4 % | −$12.739.900 | -14.9 % | -20.7 % a -9.5 % | −$12.872.800 (sin 2026-12-13) | −$13.442.000 | 0.1778 / 0.1798 | 83 (1.0 %) |  |
| v2: todas | observada | 4416 | 50.0 % | −$3.158.500 | -7.2 % | -8.3 % a -6.0 % | −$3.052.900 (sin 2026-12-11) | −$3.162.200 | 0.2457 / 0.2482 | 87 (2.0 %) |  |
| v2: todas | sin referencia | 9907 | 36.5 % | −$23.797.500 | -24.0 % | -26.7 % a -21.3 % | −$23.247.100 (sin 2026-12-11) | −$23.715.400 | – / – | 3 (0.0 %) |  |
| v2: con precio justo | todas | 12979 | 39.0 % | −$15.898.400 | -12.2 % | -16.2 % a -8.5 % | −$15.823.300 (sin 2026-12-13) | −$16.573.000 | 0.2009 / 0.203 | 170 (1.3 %) | {'no_jugo': 209, 'por_verificar': 224, 'pendiente': 577} |
| v2: con precio justo | estimada | 8563 | 33.4 % | −$12.739.900 | -14.9 % | -20.7 % a -9.5 % | −$12.872.800 (sin 2026-12-13) | −$13.442.000 | 0.1778 / 0.1798 | 83 (1.0 %) |  |
| v2: con precio justo | observada | 4416 | 50.0 % | −$3.158.500 | -7.2 % | -8.3 % a -6.0 % | −$3.052.900 (sin 2026-12-11) | −$3.162.200 | 0.2457 / 0.2482 | 87 (2.0 %) |  |
| v2: Valor | todas | 0 | – | – | – | – | – | – | – | – | {} |
| v2: Buena | todas | 10 | 70.0 % | +$22.900 | 22.9 % | -21.9 % a 69.6 % | +$2.400 (sin 2026-12-14) | +$13.600 | 0.2043 / 0.2108 | 0 (0.0 %) | {'no_jugo': 1} |
| v2: Buena | observada | 10 | 70.0 % | +$22.900 | 22.9 % | -21.9 % a 69.6 % | +$2.400 (sin 2026-12-14) | +$13.600 | 0.2043 / 0.2108 | 0 (0.0 %) |  |
| v2: Limpia | todas | 41 | 53.7 % | −$15.800 | -3.9 % | -33.2 % a 27.9 % | −$44.000 (sin 2026-12-19) | −$37.700 | 0.2406 / 0.2391 | 2 (4.9 %) | {'no_jugo': 1, 'pendiente': 3} |
| v2: Limpia | observada | 41 | 53.7 % | −$15.800 | -3.9 % | -33.2 % a 27.9 % | −$44.000 (sin 2026-12-19) | −$37.700 | 0.2406 / 0.2391 | 2 (4.9 %) |  |
| v2: Buena/Limpia, una por partido | todas | 24 | 45.8 % | −$41.900 | -17.5 % | -54.3 % a 19.6 % | −$56.200 (sin 2026-12-19) | −$53.100 | 0.2451 / 0.2435 | 1 (4.2 %) | {'pendiente': 1, 'no_jugo': 2} |
| v2: Buena/Limpia, una por partido | observada | 24 | 45.8 % | −$41.900 | -17.5 % | -54.3 % a 19.6 % | −$56.200 (sin 2026-12-19) | −$53.100 | 0.2451 / 0.2435 | 1 (4.2 %) |  |
| v2: una por jugador y estadística, ventaja + | todas | 289 | 52.6 % | +$240.400 | 8.3 % | -10.0 % a 28.4 % | +$100.200 (sin 2026-12-13) | +$83.600 | 0.2356 / 0.2363 | 8 (2.8 %) | {'no_jugo': 6, 'pendiente': 19} |
| v2: una por jugador y estadística, ventaja + | estimada | 154 | 48.1 % | +$173.400 | 11.3 % | -14.0 % a 40.6 % | +$42.400 (sin 2026-12-13) | +$42.200 | 0.2378 / 0.2383 | 2 (1.3 %) |  |
| v2: una por jugador y estadística, ventaja + | observada | 135 | 57.8 % | +$67.000 | 5.0 % | -11.3 % a 22.3 % | +$27.400 (sin 2026-12-12) | +$30.500 | 0.2331 / 0.2341 | 6 (4.4 %) |  |
| v2: extremo bajo > 0 | todas | 158 | 44.9 % | −$8.000 | -0.5 % | -21.2 % a 24.8 % | −$61.000 (sin 2026-12-13) | −$122.500 | 0.2217 / 0.2227 | 2 (1.3 %) | {'no_jugo': 4, 'por_verificar': 4, 'pendiente': 7} |
| v2: extremo bajo > 0 | estimada | 99 | 40.4 % | −$5.300 | -0.5 % | -29.2 % a 35.2 % | −$72.500 (sin 2026-12-13) | −$119.800 | 0.2126 / 0.2134 | 1 (1.0 %) |  |
| v2: extremo bajo > 0 | observada | 59 | 52.5 % | −$2.700 | -0.5 % | -24.6 % a 26.0 % | −$74.400 (sin 2026-12-12) | −$31.200 | 0.2372 / 0.2382 | 1 (1.7 %) |  |

Ref. externa: «observada» = 2+ casas con los dos lados; «estimada» = el lado que falta se reconstruye con un margen supuesto. La cuota de Betano es siempre la capturada al registrar; no se verificó si se podía tomar a ese precio.
