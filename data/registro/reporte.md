# Reporte Prop Lab — 2026-12-28T21:39-03:00

_Resultados SIMULADOS a importe fijo por fila. No son apuestas reales ni recomendaciones._ Monto simulado: $10.000 por fila.

Registro: 39979 filas; estados {'liquidada': 37752, 'por_verificar': 586, 'no_jugo': 429, 'pendiente': 1212}. v2: {'liquidada': 29808, 'no_jugo': 386, 'por_verificar': 509, 'pendiente': 1212}.

| Cohorte | Ref. externa | n liq. | Acierto | Neto simulado | ROI | IC 95 % (partido) | Sin mejor día | Sin mejor partido | Brier mercado sin margen / Betano (mismas filas) | CLV n (cob.) | Fuera del denominador |
|---|---|---|---|---|---|---|---|---|---|---|---|
| v2: todas | todas | 29808 | 38.0 % | −$50.010.100 | -16.8 % | -19.2 % a -14.4 % | −$49.541.700 (sin 2026-12-27) | −$50.573.700 | 0.2022 / 0.2041 | 595 (2.0 %) | {'no_jugo': 386, 'por_verificar': 509, 'pendiente': 1212} |
| v2: todas | estimada | 11091 | 33.4 % | −$15.165.300 | -13.7 % | -19.0 % a -8.4 % | −$15.983.000 (sin 2026-12-22) | −$15.867.400 | 0.1794 / 0.1813 | 213 (1.9 %) |  |
| v2: todas | observada | 5741 | 50.0 % | −$4.070.800 | -7.1 % | -8.0 % a -6.1 % | −$4.017.300 (sin 2026-12-27) | −$4.085.500 | 0.2461 / 0.2481 | 372 (6.5 %) |  |
| v2: todas | sin referencia | 12976 | 36.7 % | −$30.774.000 | -23.7 % | -26.4 % a -21.1 % | −$30.407.300 (sin 2026-12-21) | −$30.890.000 | – / – | 10 (0.1 %) |  |
| v2: con precio justo | todas | 16832 | 39.1 % | −$19.236.100 | -11.4 % | -15.1 % a -7.7 % | −$19.876.800 (sin 2026-12-22) | −$19.910.700 | 0.2022 / 0.2041 | 585 (3.5 %) | {'no_jugo': 209, 'por_verificar': 274, 'pendiente': 687} |
| v2: con precio justo | estimada | 11091 | 33.4 % | −$15.165.300 | -13.7 % | -19.0 % a -8.4 % | −$15.983.000 (sin 2026-12-22) | −$15.867.400 | 0.1794 / 0.1813 | 213 (1.9 %) |  |
| v2: con precio justo | observada | 5741 | 50.0 % | −$4.070.800 | -7.1 % | -8.0 % a -6.1 % | −$4.017.300 (sin 2026-12-27) | −$4.085.500 | 0.2461 / 0.2481 | 372 (6.5 %) |  |
| v2: Valor | todas | 0 | – | – | – | – | – | – | – | – | {} |
| v2: Buena | todas | 16 | 75.0 % | +$60.500 | 37.8 % | -6.9 % a 76.1 % | +$40.000 (sin 2026-12-14) | +$37.800 | 0.2117 / 0.2228 | 6 (37.5 %) | {'no_jugo': 1, 'pendiente': 1} |
| v2: Buena | observada | 16 | 75.0 % | +$60.500 | 37.8 % | -6.9 % a 76.1 % | +$40.000 (sin 2026-12-14) | +$37.800 | 0.2117 / 0.2228 | 6 (37.5 %) |  |
| v2: Limpia | todas | 57 | 49.1 % | −$66.300 | -11.6 % | -36.9 % a 14.8 % | −$94.500 (sin 2026-12-19) | −$88.200 | 0.2524 / 0.2503 | 15 (26.3 %) | {'no_jugo': 1, 'pendiente': 4} |
| v2: Limpia | observada | 57 | 49.1 % | −$66.300 | -11.6 % | -36.9 % a 14.8 % | −$94.500 (sin 2026-12-19) | −$88.200 | 0.2524 / 0.2503 | 15 (26.3 %) |  |
| v2: Buena/Limpia, una por partido | todas | 32 | 53.1 % | −$12.300 | -3.8 % | -37.3 % a 27.3 % | −$26.600 (sin 2026-12-19) | −$23.500 | 0.235 / 0.236 | 8 (25.0 %) | {'no_jugo': 2, 'pendiente': 1} |
| v2: Buena/Limpia, una por partido | observada | 32 | 53.1 % | −$12.300 | -3.8 % | -37.3 % a 27.3 % | −$26.600 (sin 2026-12-19) | −$23.500 | 0.235 / 0.236 | 8 (25.0 %) |  |
| v2: una por jugador y estadística, ventaja + | todas | 365 | 51.8 % | +$142.200 | 3.9 % | -11.1 % a 19.7 % | +$2.000 (sin 2026-12-13) | −$14.600 | 0.2327 / 0.2353 | 33 (9.0 %) | {'no_jugo': 6, 'por_verificar': 3, 'pendiente': 15} |
| v2: una por jugador y estadística, ventaja + | estimada | 185 | 48.6 % | +$133.600 | 7.2 % | -14.6 % a 33.0 % | +$2.600 (sin 2026-12-13) | +$2.400 | 0.2255 / 0.2306 | 4 (2.2 %) |  |
| v2: una por jugador y estadística, ventaja + | observada | 180 | 55.0 % | +$8.600 | 0.5 % | -13.9 % a 15.0 % | −$31.000 (sin 2026-12-12) | −$27.900 | 0.24 / 0.2401 | 29 (16.1 %) |  |
| v2: extremo bajo > 0 | todas | 186 | 47.3 % | +$35.500 | 1.9 % | -17.1 % a 24.4 % | −$17.500 (sin 2026-12-13) | −$79.000 | 0.2181 / 0.2237 | 9 (4.8 %) | {'no_jugo': 4, 'por_verificar': 6, 'pendiente': 6} |
| v2: extremo bajo > 0 | estimada | 114 | 45.6 % | +$69.700 | 6.1 % | -21.0 % a 38.2 % | +$2.500 (sin 2026-12-13) | −$44.800 | 0.2003 / 0.21 | 3 (2.6 %) |  |
| v2: extremo bajo > 0 | observada | 72 | 50.0 % | −$34.200 | -4.7 % | -28.9 % a 20.5 % | −$105.900 (sin 2026-12-12) | −$62.700 | 0.2463 / 0.2454 | 6 (8.3 %) |  |

Ref. externa: «observada» = 2+ casas con los dos lados; «estimada» = el lado que falta se reconstruye con un margen supuesto. La cuota de Betano es siempre la capturada al registrar; no se verificó si se podía tomar a ese precio.
