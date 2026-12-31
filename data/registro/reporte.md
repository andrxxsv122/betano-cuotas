# Reporte Prop Lab — 2026-12-30T22:43-03:00

_Resultados SIMULADOS a importe fijo por fila. No son apuestas reales ni recomendaciones._ Monto simulado: $10.000 por fila.

Registro: 44109 filas; estados {'liquidada': 40107, 'por_verificar': 586, 'no_jugo': 429, 'pendiente': 2987}. v2: {'liquidada': 32163, 'no_jugo': 386, 'por_verificar': 509, 'pendiente': 2987}.

| Cohorte | Ref. externa | n liq. | Acierto | Neto simulado | ROI | IC 95 % (partido) | Sin mejor día | Sin mejor partido | Brier mercado sin margen / Betano (mismas filas) | CLV n (cob.) | Fuera del denominador |
|---|---|---|---|---|---|---|---|---|---|---|---|
| v2: todas | todas | 32163 | 38.0 % | −$54.010.100 | -16.8 % | -19.0 % a -14.5 % | −$53.541.700 (sin 2026-12-27) | −$54.573.700 | 0.202 / 0.2038 | 932 (2.9 %) | {'no_jugo': 386, 'por_verificar': 509, 'pendiente': 2987} |
| v2: todas | estimada | 11984 | 33.5 % | −$16.239.200 | -13.6 % | -18.7 % a -8.6 % | −$17.056.900 (sin 2026-12-22) | −$16.941.300 | 0.1793 / 0.1811 | 375 (3.1 %) |  |
| v2: todas | observada | 6164 | 50.1 % | −$4.364.500 | -7.1 % | -8.0 % a -6.1 % | −$4.311.000 (sin 2026-12-27) | −$4.379.200 | 0.246 / 0.2479 | 544 (8.8 %) |  |
| v2: todas | sin referencia | 14015 | 36.6 % | −$33.406.400 | -23.8 % | -26.3 % a -21.4 % | −$33.039.700 (sin 2026-12-21) | −$33.522.400 | – / – | 13 (0.1 %) |  |
| v2: con precio justo | todas | 18148 | 39.1 % | −$20.603.700 | -11.4 % | -14.9 % a -8.0 % | −$21.244.400 (sin 2026-12-22) | −$21.278.300 | 0.202 / 0.2038 | 919 (5.1 %) | {'no_jugo': 209, 'por_verificar': 274, 'pendiente': 1842} |
| v2: con precio justo | estimada | 11984 | 33.5 % | −$16.239.200 | -13.6 % | -18.7 % a -8.6 % | −$17.056.900 (sin 2026-12-22) | −$16.941.300 | 0.1793 / 0.1811 | 375 (3.1 %) |  |
| v2: con precio justo | observada | 6164 | 50.1 % | −$4.364.500 | -7.1 % | -8.0 % a -6.1 % | −$4.311.000 (sin 2026-12-27) | −$4.379.200 | 0.246 / 0.2479 | 544 (8.8 %) |  |
| v2: Valor | todas | 0 | – | – | – | – | – | – | – | – | {} |
| v2: Buena | todas | 17 | 70.6 % | +$50.500 | 29.7 % | -15.1 % a 66.8 % | +$30.000 (sin 2026-12-14) | +$27.800 | 0.2243 / 0.23 | 7 (41.2 %) | {'no_jugo': 1} |
| v2: Buena | observada | 17 | 70.6 % | +$50.500 | 29.7 % | -15.1 % a 66.8 % | +$30.000 (sin 2026-12-14) | +$27.800 | 0.2243 / 0.23 | 7 (41.2 %) |  |
| v2: Limpia | todas | 65 | 50.8 % | −$56.000 | -8.6 % | -31.4 % a 14.2 % | −$84.200 (sin 2026-12-19) | −$77.900 | 0.251 / 0.2493 | 23 (35.4 %) | {'no_jugo': 1, 'pendiente': 7} |
| v2: Limpia | observada | 65 | 50.8 % | −$56.000 | -8.6 % | -31.4 % a 14.2 % | −$84.200 (sin 2026-12-19) | −$77.900 | 0.251 / 0.2493 | 23 (35.4 %) |  |
| v2: Buena/Limpia, una por partido | todas | 35 | 54.3 % | −$6.000 | -1.7 % | -32.2 % a 27.3 % | −$22.300 (sin 2026-12-29) | −$17.200 | 0.238 / 0.2372 | 11 (31.4 %) | {'no_jugo': 2, 'pendiente': 1} |
| v2: Buena/Limpia, una por partido | observada | 35 | 54.3 % | −$6.000 | -1.7 % | -32.2 % a 27.3 % | −$22.300 (sin 2026-12-29) | −$17.200 | 0.238 / 0.2372 | 11 (31.4 %) |  |
| v2: una por jugador y estadística, ventaja + | todas | 392 | 52.0 % | +$146.800 | 3.7 % | -10.5 % a 18.9 % | +$6.600 (sin 2026-12-13) | −$10.000 | 0.2313 / 0.2336 | 48 (12.2 %) | {'no_jugo': 6, 'por_verificar': 3, 'pendiente': 46} |
| v2: una por jugador y estadística, ventaja + | estimada | 198 | 48.5 % | +$120.200 | 6.1 % | -14.6 % a 28.5 % | −$10.800 (sin 2026-12-13) | −$11.000 | 0.2233 / 0.228 | 6 (3.0 %) |  |
| v2: una por jugador y estadística, ventaja + | observada | 194 | 55.7 % | +$26.600 | 1.4 % | -12.3 % a 14.6 % | −$13.000 (sin 2026-12-12) | −$9.900 | 0.2395 / 0.2394 | 42 (21.6 %) |  |
| v2: extremo bajo > 0 | todas | 198 | 48.0 % | +$58.500 | 3.0 % | -15.2 % a 24.1 % | +$5.500 (sin 2026-12-13) | −$56.000 | 0.2212 / 0.2261 | 18 (9.1 %) | {'no_jugo': 4, 'por_verificar': 6, 'pendiente': 28} |
| v2: extremo bajo > 0 | estimada | 121 | 46.3 % | +$83.000 | 6.9 % | -18.3 % a 38.3 % | +$15.800 (sin 2026-12-13) | −$31.500 | 0.2041 / 0.2132 | 7 (5.8 %) |  |
| v2: extremo bajo > 0 | observada | 77 | 50.6 % | −$24.500 | -3.2 % | -25.6 % a 20.5 % | −$96.200 (sin 2026-12-12) | −$53.000 | 0.2482 / 0.2464 | 11 (14.3 %) |  |

Ref. externa: «observada» = 2+ casas con los dos lados; «estimada» = el lado que falta se reconstruye con un margen supuesto. La cuota de Betano es siempre la capturada al registrar; no se verificó si se podía tomar a ese precio.
