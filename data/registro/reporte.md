# Reporte Prop Lab — 2026-12-27T17:09-03:00

_Resultados SIMULADOS a importe fijo por fila. No son apuestas reales ni recomendaciones._ Monto simulado: $10.000 por fila.

Registro: 38767 filas; estados {'liquidada': 36818, 'por_verificar': 586, 'no_jugo': 429, 'pendiente': 934}. v2: {'liquidada': 28874, 'no_jugo': 386, 'por_verificar': 509, 'pendiente': 934}.

| Cohorte | Ref. externa | n liq. | Acierto | Neto simulado | ROI | IC 95 % (partido) | Sin mejor día | Sin mejor partido | Brier mercado sin margen / Betano (mismas filas) | CLV n (cob.) | Fuera del denominador |
|---|---|---|---|---|---|---|---|---|---|---|---|
| v2: todas | todas | 28874 | 38.0 % | −$49.541.700 | -17.2 % | -19.5 % a -14.8 % | −$48.578.500 (sin 2026-12-22) | −$50.105.300 | 0.2016 / 0.2036 | 543 (1.9 %) | {'no_jugo': 386, 'por_verificar': 509, 'pendiente': 934} |
| v2: todas | estimada | 10735 | 33.3 % | −$15.639.400 | -14.6 % | -19.8 % a -9.2 % | −$16.457.100 (sin 2026-12-22) | −$16.341.500 | 0.1783 / 0.1804 | 203 (1.9 %) |  |
| v2: todas | observada | 5585 | 50.0 % | −$4.017.300 | -7.2 % | -8.1 % a -6.2 % | −$3.911.700 (sin 2026-12-11) | −$4.021.000 | 0.2463 / 0.2481 | 330 (5.9 %) |  |
| v2: todas | sin referencia | 12554 | 36.7 % | −$29.885.000 | -23.8 % | -26.5 % a -21.1 % | −$29.518.300 (sin 2026-12-21) | −$30.001.000 | – / – | 10 (0.1 %) |  |
| v2: con precio justo | todas | 16320 | 39.0 % | −$19.656.700 | -12.0 % | -15.7 % a -8.4 % | −$20.297.400 (sin 2026-12-22) | −$20.331.300 | 0.2016 / 0.2036 | 533 (3.3 %) | {'no_jugo': 209, 'por_verificar': 274, 'pendiente': 512} |
| v2: con precio justo | estimada | 10735 | 33.3 % | −$15.639.400 | -14.6 % | -19.8 % a -9.2 % | −$16.457.100 (sin 2026-12-22) | −$16.341.500 | 0.1783 / 0.1804 | 203 (1.9 %) |  |
| v2: con precio justo | observada | 5585 | 50.0 % | −$4.017.300 | -7.2 % | -8.1 % a -6.2 % | −$3.911.700 (sin 2026-12-11) | −$4.021.000 | 0.2463 / 0.2481 | 330 (5.9 %) |  |
| v2: Valor | todas | 0 | – | – | – | – | – | – | – | – | {} |
| v2: Buena | todas | 14 | 71.4 % | +$42.300 | 30.2 % | -14.9 % a 71.8 % | +$21.800 (sin 2026-12-14) | +$19.600 | 0.2131 / 0.2223 | 4 (28.6 %) | {'no_jugo': 1, 'pendiente': 2} |
| v2: Buena | observada | 14 | 71.4 % | +$42.300 | 30.2 % | -14.9 % a 71.8 % | +$21.800 (sin 2026-12-14) | +$19.600 | 0.2131 / 0.2223 | 4 (28.6 %) |  |
| v2: Limpia | todas | 55 | 49.1 % | −$63.800 | -11.6 % | -36.7 % a 16.1 % | −$92.000 (sin 2026-12-19) | −$85.700 | 0.2541 / 0.2519 | 13 (23.6 %) | {'no_jugo': 1, 'pendiente': 2} |
| v2: Limpia | observada | 55 | 49.1 % | −$63.800 | -11.6 % | -36.7 % a 16.1 % | −$92.000 (sin 2026-12-19) | −$85.700 | 0.2541 / 0.2519 | 13 (23.6 %) |  |
| v2: Buena/Limpia, una por partido | todas | 31 | 51.6 % | −$22.500 | -7.3 % | -37.5 % a 23.8 % | −$36.800 (sin 2026-12-19) | −$33.700 | 0.2353 / 0.2354 | 7 (22.6 %) | {'no_jugo': 2, 'pendiente': 1} |
| v2: Buena/Limpia, una por partido | observada | 31 | 51.6 % | −$22.500 | -7.3 % | -37.5 % a 23.8 % | −$36.800 (sin 2026-12-19) | −$33.700 | 0.2353 / 0.2354 | 7 (22.6 %) |  |
| v2: una por jugador y estadística, ventaja + | todas | 350 | 51.7 % | +$144.500 | 4.1 % | -11.8 % a 21.4 % | +$4.300 (sin 2026-12-13) | −$12.300 | 0.2317 / 0.2344 | 26 (7.4 %) | {'no_jugo': 6, 'por_verificar': 3, 'pendiente': 15} |
| v2: una por jugador y estadística, ventaja + | estimada | 181 | 48.6 % | +$139.100 | 7.7 % | -14.4 % a 33.7 % | +$8.100 (sin 2026-12-13) | +$7.900 | 0.224 / 0.2291 | 4 (2.2 %) |  |
| v2: una por jugador y estadística, ventaja + | observada | 169 | 55.0 % | +$5.400 | 0.3 % | -15.6 % a 15.9 % | −$34.200 (sin 2026-12-12) | −$31.100 | 0.24 / 0.2401 | 22 (13.0 %) |  |
| v2: extremo bajo > 0 | todas | 178 | 46.1 % | +$4.400 | 0.2 % | -20.1 % a 23.2 % | −$48.600 (sin 2026-12-13) | −$110.100 | 0.2181 / 0.2236 | 7 (3.9 %) | {'no_jugo': 4, 'por_verificar': 6, 'pendiente': 8} |
| v2: extremo bajo > 0 | estimada | 111 | 44.1 % | +$48.600 | 4.4 % | -22.5 % a 36.3 % | −$18.600 (sin 2026-12-13) | −$65.900 | 0.2019 / 0.2112 | 3 (2.7 %) |  |
| v2: extremo bajo > 0 | observada | 67 | 49.3 % | −$44.200 | -6.6 % | -32.4 % a 20.5 % | −$115.900 (sin 2026-12-12) | −$72.700 | 0.2448 / 0.2442 | 4 (6.0 %) |  |

Ref. externa: «observada» = 2+ casas con los dos lados; «estimada» = el lado que falta se reconstruye con un margen supuesto. La cuota de Betano es siempre la capturada al registrar; no se verificó si se podía tomar a ese precio.
