# Reporte Prop Lab — 2026-12-29T20:42-03:00

_Resultados SIMULADOS a importe fijo por fila. No son apuestas reales ni recomendaciones._ Monto simulado: $10.000 por fila.

Registro: 41122 filas; estados {'liquidada': 38964, 'por_verificar': 586, 'no_jugo': 429, 'pendiente': 1143}. v2: {'liquidada': 31020, 'no_jugo': 386, 'por_verificar': 509, 'pendiente': 1143}.

| Cohorte | Ref. externa | n liq. | Acierto | Neto simulado | ROI | IC 95 % (partido) | Sin mejor día | Sin mejor partido | Brier mercado sin margen / Betano (mismas filas) | CLV n (cob.) | Fuera del denominador |
|---|---|---|---|---|---|---|---|---|---|---|---|
| v2: todas | todas | 31020 | 38.0 % | −$52.558.400 | -16.9 % | -19.3 % a -14.7 % | −$52.090.000 (sin 2026-12-27) | −$53.122.000 | 0.2021 / 0.204 | 747 (2.4 %) | {'no_jugo': 386, 'por_verificar': 509, 'pendiente': 1143} |
| v2: todas | estimada | 11545 | 33.5 % | −$15.705.700 | -13.6 % | -18.7 % a -8.3 % | −$16.523.400 (sin 2026-12-22) | −$16.407.800 | 0.1793 / 0.1812 | 276 (2.4 %) |  |
| v2: todas | observada | 5974 | 50.1 % | −$4.244.000 | -7.1 % | -8.0 % a -6.1 % | −$4.190.500 (sin 2026-12-27) | −$4.258.700 | 0.2461 / 0.248 | 458 (7.7 %) |  |
| v2: todas | sin referencia | 13501 | 36.5 % | −$32.608.700 | -24.2 % | -26.6 % a -21.7 % | −$32.242.000 (sin 2026-12-21) | −$32.724.700 | – / – | 13 (0.1 %) |  |
| v2: con precio justo | todas | 17519 | 39.1 % | −$19.949.700 | -11.4 % | -14.8 % a -7.8 % | −$20.590.400 (sin 2026-12-22) | −$20.624.300 | 0.2021 / 0.204 | 734 (4.2 %) | {'no_jugo': 209, 'por_verificar': 274, 'pendiente': 629} |
| v2: con precio justo | estimada | 11545 | 33.5 % | −$15.705.700 | -13.6 % | -18.7 % a -8.3 % | −$16.523.400 (sin 2026-12-22) | −$16.407.800 | 0.1793 / 0.1812 | 276 (2.4 %) |  |
| v2: con precio justo | observada | 5974 | 50.1 % | −$4.244.000 | -7.1 % | -8.0 % a -6.1 % | −$4.190.500 (sin 2026-12-27) | −$4.258.700 | 0.2461 / 0.248 | 458 (7.7 %) |  |
| v2: Valor | todas | 0 | – | – | – | – | – | – | – | – | {} |
| v2: Buena | todas | 17 | 70.6 % | +$50.500 | 29.7 % | -15.1 % a 66.8 % | +$30.000 (sin 2026-12-14) | +$27.800 | 0.2243 / 0.23 | 7 (41.2 %) | {'no_jugo': 1} |
| v2: Buena | observada | 17 | 70.6 % | +$50.500 | 29.7 % | -15.1 % a 66.8 % | +$30.000 (sin 2026-12-14) | +$27.800 | 0.2243 / 0.23 | 7 (41.2 %) |  |
| v2: Limpia | todas | 61 | 49.2 % | −$69.800 | -11.4 % | -35.0 % a 13.0 % | −$98.000 (sin 2026-12-19) | −$91.700 | 0.2524 / 0.2505 | 19 (31.1 %) | {'no_jugo': 1, 'pendiente': 4} |
| v2: Limpia | observada | 61 | 49.2 % | −$69.800 | -11.4 % | -35.0 % a 13.0 % | −$98.000 (sin 2026-12-19) | −$91.700 | 0.2524 / 0.2505 | 19 (31.1 %) |  |
| v2: Buena/Limpia, una por partido | todas | 33 | 51.5 % | −$22.300 | -6.8 % | -38.8 % a 23.8 % | −$36.600 (sin 2026-12-19) | −$33.500 | 0.2407 / 0.2394 | 9 (27.3 %) | {'no_jugo': 2, 'pendiente': 2} |
| v2: Buena/Limpia, una por partido | observada | 33 | 51.5 % | −$22.300 | -6.8 % | -38.8 % a 23.8 % | −$36.600 (sin 2026-12-19) | −$33.500 | 0.2407 / 0.2394 | 9 (27.3 %) |  |
| v2: una por jugador y estadística, ventaja + | todas | 380 | 51.8 % | +$124.900 | 3.3 % | -10.9 % a 19.6 % | −$15.300 (sin 2026-12-13) | −$31.900 | 0.2313 / 0.2337 | 40 (10.5 %) | {'no_jugo': 6, 'por_verificar': 3, 'pendiente': 12} |
| v2: una por jugador y estadística, ventaja + | estimada | 192 | 48.4 % | +$109.300 | 5.7 % | -14.8 % a 29.5 % | −$21.700 (sin 2026-12-13) | −$21.900 | 0.2228 / 0.2278 | 4 (2.1 %) |  |
| v2: una por jugador y estadística, ventaja + | observada | 188 | 55.3 % | +$15.600 | 0.8 % | -13.3 % a 14.6 % | −$24.000 (sin 2026-12-12) | −$20.900 | 0.24 / 0.2398 | 36 (19.1 %) |  |
| v2: extremo bajo > 0 | todas | 192 | 47.9 % | +$46.000 | 2.4 % | -16.8 % a 24.3 % | −$7.000 (sin 2026-12-13) | −$68.500 | 0.2186 / 0.2239 | 13 (6.8 %) | {'no_jugo': 4, 'por_verificar': 6, 'pendiente': 6} |
| v2: extremo bajo > 0 | estimada | 117 | 46.2 % | +$73.700 | 6.3 % | -19.8 % a 36.2 % | +$6.500 (sin 2026-12-13) | −$40.800 | 0.2002 / 0.21 | 4 (3.4 %) |  |
| v2: extremo bajo > 0 | observada | 75 | 50.7 % | −$27.700 | -3.7 % | -27.1 % a 19.7 % | −$99.400 (sin 2026-12-12) | −$56.200 | 0.2474 / 0.2456 | 9 (12.0 %) |  |

Ref. externa: «observada» = 2+ casas con los dos lados; «estimada» = el lado que falta se reconstruye con un margen supuesto. La cuota de Betano es siempre la capturada al registrar; no se verificó si se podía tomar a ese precio.
