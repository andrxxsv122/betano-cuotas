# Reporte Prop Lab — 2027-01-02T06:22-03:00

_Resultados SIMULADOS a importe fijo por fila. No son apuestas reales ni recomendaciones._ Monto simulado: $10.000 por fila.

Registro: 48337 filas; estados {'liquidada': 46917, 'por_verificar': 846, 'no_jugo': 574}. v2: {'liquidada': 38973, 'no_jugo': 531, 'por_verificar': 769}.

| Cohorte | Ref. externa | n liq. | Acierto | Neto simulado | ROI | IC 95 % (partido) | Sin mejor día | Sin mejor partido | Brier mercado sin margen / Betano (mismas filas) | CLV n (cob.) | Fuera del denominador |
|---|---|---|---|---|---|---|---|---|---|---|---|
| v2: todas | todas | 38973 | 38.1 % | −$67.173.900 | -17.2 % | -19.2 % a -15.4 % | −$66.705.500 (sin 2026-12-27) | −$67.737.500 | 0.2011 / 0.2027 | 1334 (3.4 %) | {'no_jugo': 531, 'por_verificar': 769} |
| v2: todas | estimada | 14318 | 33.3 % | −$21.574.900 | -15.1 % | -19.4 % a -10.8 % | −$22.392.600 (sin 2026-12-22) | −$22.277.000 | 0.1779 / 0.1794 | 541 (3.8 %) |  |
| v2: todas | observada | 7374 | 50.0 % | −$5.321.900 | -7.2 % | -8.0 % a -6.4 % | −$5.268.400 (sin 2026-12-27) | −$5.336.600 | 0.2462 / 0.2477 | 773 (10.5 %) |  |
| v2: todas | sin referencia | 17281 | 37.0 % | −$40.277.100 | -23.3 % | -25.4 % a -21.2 % | −$39.910.400 (sin 2026-12-21) | −$40.393.100 | – / – | 20 (0.1 %) |  |
| v2: con precio justo | todas | 21692 | 39.0 % | −$26.896.800 | -12.4 % | -15.5 % a -9.5 % | −$27.537.500 (sin 2026-12-22) | −$27.571.400 | 0.2011 / 0.2027 | 1314 (6.1 %) | {'no_jugo': 298, 'por_verificar': 381} |
| v2: con precio justo | estimada | 14318 | 33.3 % | −$21.574.900 | -15.1 % | -19.4 % a -10.8 % | −$22.392.600 (sin 2026-12-22) | −$22.277.000 | 0.1779 / 0.1794 | 541 (3.8 %) |  |
| v2: con precio justo | observada | 7374 | 50.0 % | −$5.321.900 | -7.2 % | -8.0 % a -6.4 % | −$5.268.400 (sin 2026-12-27) | −$5.336.600 | 0.2462 / 0.2477 | 773 (10.5 %) |  |
| v2: Valor | todas | 0 | – | – | – | – | – | – | – | – | {} |
| v2: Buena | todas | 17 | 70.6 % | +$50.500 | 29.7 % | -15.1 % a 66.8 % | +$30.000 (sin 2026-12-14) | +$27.800 | 0.2243 / 0.23 | 7 (41.2 %) | {'no_jugo': 2} |
| v2: Buena | observada | 17 | 70.6 % | +$50.500 | 29.7 % | -15.1 % a 66.8 % | +$30.000 (sin 2026-12-14) | +$27.800 | 0.2243 / 0.23 | 7 (41.2 %) |  |
| v2: Limpia | todas | 84 | 52.4 % | −$48.100 | -5.7 % | -23.2 % a 13.8 % | −$76.300 (sin 2026-12-19) | −$70.000 | 0.2442 / 0.2428 | 39 (46.4 %) | {'no_jugo': 1} |
| v2: Limpia | observada | 84 | 52.4 % | −$48.100 | -5.7 % | -23.2 % a 13.8 % | −$76.300 (sin 2026-12-19) | −$70.000 | 0.2442 / 0.2428 | 39 (46.4 %) |  |
| v2: Buena/Limpia, una por partido | todas | 41 | 51.2 % | −$32.500 | -7.9 % | -33.9 % a 21.6 % | −$48.800 (sin 2026-12-29) | −$43.700 | 0.236 / 0.2344 | 16 (39.0 %) | {'no_jugo': 3} |
| v2: Buena/Limpia, una por partido | observada | 41 | 51.2 % | −$32.500 | -7.9 % | -33.9 % a 21.6 % | −$48.800 (sin 2026-12-29) | −$43.700 | 0.236 / 0.2344 | 16 (39.0 %) |  |
| v2: una por jugador y estadística, ventaja + | todas | 483 | 51.3 % | +$102.400 | 2.1 % | -10.1 % a 14.9 % | −$37.800 (sin 2026-12-13) | −$54.400 | 0.2299 / 0.2317 | 71 (14.7 %) | {'no_jugo': 7, 'por_verificar': 5} |
| v2: una por jugador y estadística, ventaja + | estimada | 243 | 49.0 % | +$151.900 | 6.3 % | -12.1 % a 27.3 % | +$20.900 (sin 2026-12-13) | +$20.700 | 0.2203 / 0.2246 | 12 (4.9 %) |  |
| v2: una por jugador y estadística, ventaja + | observada | 240 | 53.8 % | −$49.500 | -2.1 % | -13.5 % a 9.6 % | −$89.100 (sin 2026-12-12) | −$86.000 | 0.2396 / 0.2389 | 59 (24.6 %) |  |
| v2: extremo bajo > 0 | todas | 247 | 48.6 % | +$49.700 | 2.0 % | -13.7 % a 19.2 % | −$3.300 (sin 2026-12-13) | −$64.800 | 0.2197 / 0.2239 | 28 (11.3 %) | {'no_jugo': 6, 'por_verificar': 7} |
| v2: extremo bajo > 0 | estimada | 148 | 50.0 % | +$176.700 | 11.9 % | -11.1 % a 37.4 % | +$80.500 (sin 2026-12-30) | +$62.200 | 0.1992 / 0.2085 | 13 (8.8 %) |  |
| v2: extremo bajo > 0 | observada | 99 | 46.5 % | −$127.000 | -12.8 % | -32.8 % a 8.1 % | −$198.700 (sin 2026-12-12) | −$155.500 | 0.2503 / 0.2469 | 15 (15.2 %) |  |

Ref. externa: «observada» = 2+ casas con los dos lados; «estimada» = el lado que falta se reconstruye con un margen supuesto. La cuota de Betano es siempre la capturada al registrar; no se verificó si se podía tomar a ese precio.
