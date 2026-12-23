# Reporte Prop Lab — 2026-12-23T20:39-03:00

_Resultados SIMULADOS a importe fijo por fila. No son apuestas reales ni recomendaciones._ Monto simulado: $10.000 por fila.

Registro: 35757 filas; estados {'liquidada': 33179, 'por_verificar': 543, 'no_jugo': 429, 'pendiente': 1606}. v2: {'liquidada': 25235, 'no_jugo': 386, 'por_verificar': 466, 'pendiente': 1606}.

| Cohorte | Ref. externa | n liq. | Acierto | Neto simulado | ROI | IC 95 % (partido) | Sin mejor día | Sin mejor partido | Brier mercado sin margen / Betano (mismas filas) | CLV n (cob.) | Fuera del denominador |
|---|---|---|---|---|---|---|---|---|---|---|---|
| v2: todas | todas | 25235 | 38.0 % | −$42.888.100 | -17.0 % | -19.7 % a -14.4 % | −$41.924.900 (sin 2026-12-22) | −$43.451.700 | 0.2015 / 0.2039 | 213 (0.8 %) | {'no_jugo': 386, 'por_verificar': 466, 'pendiente': 1606} |
| v2: todas | estimada | 9455 | 33.5 % | −$13.558.500 | -14.3 % | -20.1 % a -8.6 % | −$14.376.200 (sin 2026-12-22) | −$14.260.600 | 0.1786 / 0.1812 | 101 (1.1 %) |  |
| v2: todas | observada | 4880 | 49.9 % | −$3.561.500 | -7.3 % | -8.4 % a -6.1 % | −$3.455.900 (sin 2026-12-11) | −$3.565.200 | 0.2457 / 0.2481 | 109 (2.2 %) |  |
| v2: todas | sin referencia | 10900 | 36.6 % | −$25.768.100 | -23.6 % | -26.4 % a -20.7 % | −$25.401.400 (sin 2026-12-21) | −$25.884.100 | – / – | 3 (0.0 %) |  |
| v2: con precio justo | todas | 14335 | 39.1 % | −$17.120.000 | -11.9 % | -16.1 % a -7.9 % | −$17.760.700 (sin 2026-12-22) | −$17.794.600 | 0.2015 / 0.2039 | 210 (1.5 %) | {'no_jugo': 209, 'por_verificar': 247, 'pendiente': 875} |
| v2: con precio justo | estimada | 9455 | 33.5 % | −$13.558.500 | -14.3 % | -20.1 % a -8.6 % | −$14.376.200 (sin 2026-12-22) | −$14.260.600 | 0.1786 / 0.1812 | 101 (1.1 %) |  |
| v2: con precio justo | observada | 4880 | 49.9 % | −$3.561.500 | -7.3 % | -8.4 % a -6.1 % | −$3.455.900 (sin 2026-12-11) | −$3.565.200 | 0.2457 / 0.2481 | 109 (2.2 %) |  |
| v2: Valor | todas | 0 | – | – | – | – | – | – | – | – | {} |
| v2: Buena | todas | 10 | 70.0 % | +$22.900 | 22.9 % | -21.9 % a 69.6 % | +$2.400 (sin 2026-12-14) | +$13.600 | 0.2043 / 0.2108 | 0 (0.0 %) | {'no_jugo': 1, 'pendiente': 3} |
| v2: Buena | observada | 10 | 70.0 % | +$22.900 | 22.9 % | -21.9 % a 69.6 % | +$2.400 (sin 2026-12-14) | +$13.600 | 0.2043 / 0.2108 | 0 (0.0 %) |  |
| v2: Limpia | todas | 45 | 55.6 % | −$1.500 | -0.3 % | -29.2 % a 29.8 % | −$29.700 (sin 2026-12-19) | −$23.400 | 0.2399 / 0.2387 | 3 (6.7 %) | {'no_jugo': 1, 'pendiente': 5} |
| v2: Limpia | observada | 45 | 55.6 % | −$1.500 | -0.3 % | -29.2 % a 29.8 % | −$29.700 (sin 2026-12-19) | −$23.400 | 0.2399 / 0.2387 | 3 (6.7 %) |  |
| v2: Buena/Limpia, una por partido | todas | 26 | 50.0 % | −$25.900 | -10.0 % | -45.2 % a 25.2 % | −$40.200 (sin 2026-12-19) | −$37.100 | 0.2407 / 0.2399 | 2 (7.7 %) | {'no_jugo': 2, 'pendiente': 2} |
| v2: Buena/Limpia, una por partido | observada | 26 | 50.0 % | −$25.900 | -10.0 % | -45.2 % a 25.2 % | −$40.200 (sin 2026-12-19) | −$37.100 | 0.2407 / 0.2399 | 2 (7.7 %) |  |
| v2: una por jugador y estadística, ventaja + | todas | 316 | 53.2 % | +$258.700 | 8.2 % | -8.4 % a 26.0 % | +$118.500 (sin 2026-12-13) | +$101.900 | 0.2296 / 0.2329 | 10 (3.2 %) | {'no_jugo': 6, 'por_verificar': 1, 'pendiente': 18} |
| v2: una por jugador y estadística, ventaja + | estimada | 171 | 49.1 % | +$176.900 | 10.3 % | -13.5 % a 38.2 % | +$45.900 (sin 2026-12-13) | +$45.700 | 0.2252 / 0.2307 | 2 (1.2 %) |  |
| v2: una por jugador y estadística, ventaja + | observada | 145 | 57.9 % | +$81.800 | 5.6 % | -10.4 % a 21.5 % | +$42.200 (sin 2026-12-12) | +$45.300 | 0.2347 / 0.2355 | 8 (5.5 %) |  |
| v2: extremo bajo > 0 | todas | 168 | 47.6 % | +$65.900 | 3.9 % | -16.2 % a 28.4 % | +$12.900 (sin 2026-12-13) | −$48.600 | 0.2159 / 0.2225 | 3 (1.8 %) | {'no_jugo': 4, 'por_verificar': 5, 'pendiente': 10} |
| v2: extremo bajo > 0 | estimada | 109 | 45.0 % | +$68.600 | 6.3 % | -21.2 % a 39.7 % | +$1.400 (sin 2026-12-13) | −$45.900 | 0.2043 / 0.214 | 2 (1.8 %) |  |
| v2: extremo bajo > 0 | observada | 59 | 52.5 % | −$2.700 | -0.5 % | -24.6 % a 26.0 % | −$74.400 (sin 2026-12-12) | −$31.200 | 0.2372 / 0.2382 | 1 (1.7 %) |  |

Ref. externa: «observada» = 2+ casas con los dos lados; «estimada» = el lado que falta se reconstruye con un margen supuesto. La cuota de Betano es siempre la capturada al registrar; no se verificó si se podía tomar a ese precio.
