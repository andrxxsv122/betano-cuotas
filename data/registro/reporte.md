# Reporte Prop Lab — 2026-12-22T21:42-03:00

_Resultados SIMULADOS a importe fijo por fila. No son apuestas reales ni recomendaciones._ Monto simulado: $10.000 por fila.

Registro: 34151 filas; estados {'liquidada': 31779, 'por_verificar': 503, 'no_jugo': 429, 'pendiente': 1440}. v2: {'liquidada': 23835, 'no_jugo': 386, 'por_verificar': 426, 'pendiente': 1440}.

| Cohorte | Ref. externa | n liq. | Acierto | Neto simulado | ROI | IC 95 % (partido) | Sin mejor día | Sin mejor partido | Brier mercado sin margen / Betano (mismas filas) | CLV n (cob.) | Fuera del denominador |
|---|---|---|---|---|---|---|---|---|---|---|---|
| v2: todas | todas | 23835 | 37.8 % | −$41.924.900 | -17.6 % | -20.2 % a -15.0 % | −$40.822.000 (sin 2026-12-11) | −$42.488.500 | 0.2002 / 0.2031 | 173 (0.7 %) | {'no_jugo': 386, 'por_verificar': 426, 'pendiente': 1440} |
| v2: todas | estimada | 8956 | 33.0 % | −$14.376.200 | -16.1 % | -21.9 % a -10.4 % | −$14.509.100 (sin 2026-12-13) | −$15.078.300 | 0.177 / 0.18 | 83 (0.9 %) |  |
| v2: todas | observada | 4600 | 49.9 % | −$3.384.500 | -7.4 % | -8.5 % a -6.2 % | −$3.278.900 (sin 2026-12-11) | −$3.388.200 | 0.2454 / 0.248 | 87 (1.9 %) |  |
| v2: todas | sin referencia | 10279 | 36.6 % | −$24.164.200 | -23.5 % | -26.4 % a -20.5 % | −$23.797.500 (sin 2026-12-21) | −$24.280.200 | – / – | 3 (0.0 %) |  |
| v2: con precio justo | todas | 13556 | 38.8 % | −$17.760.700 | -13.1 % | -17.0 % a -9.3 % | −$17.685.600 (sin 2026-12-13) | −$18.435.300 | 0.2002 / 0.2031 | 170 (1.3 %) | {'no_jugo': 209, 'por_verificar': 224, 'pendiente': 802} |
| v2: con precio justo | estimada | 8956 | 33.0 % | −$14.376.200 | -16.1 % | -21.9 % a -10.4 % | −$14.509.100 (sin 2026-12-13) | −$15.078.300 | 0.177 / 0.18 | 83 (0.9 %) |  |
| v2: con precio justo | observada | 4600 | 49.9 % | −$3.384.500 | -7.4 % | -8.5 % a -6.2 % | −$3.278.900 (sin 2026-12-11) | −$3.388.200 | 0.2454 / 0.248 | 87 (1.9 %) |  |
| v2: Valor | todas | 0 | – | – | – | – | – | – | – | – | {} |
| v2: Buena | todas | 10 | 70.0 % | +$22.900 | 22.9 % | -21.9 % a 69.6 % | +$2.400 (sin 2026-12-14) | +$13.600 | 0.2043 / 0.2108 | 0 (0.0 %) | {'no_jugo': 1} |
| v2: Buena | observada | 10 | 70.0 % | +$22.900 | 22.9 % | -21.9 % a 69.6 % | +$2.400 (sin 2026-12-14) | +$13.600 | 0.2043 / 0.2108 | 0 (0.0 %) |  |
| v2: Limpia | todas | 44 | 54.5 % | −$8.000 | -1.8 % | -28.8 % a 28.4 % | −$36.200 (sin 2026-12-19) | −$29.900 | 0.2419 / 0.2406 | 2 (4.5 %) | {'no_jugo': 1, 'pendiente': 1} |
| v2: Limpia | observada | 44 | 54.5 % | −$8.000 | -1.8 % | -28.8 % a 28.4 % | −$36.200 (sin 2026-12-19) | −$29.900 | 0.2419 / 0.2406 | 2 (4.5 %) |  |
| v2: Buena/Limpia, una por partido | todas | 25 | 48.0 % | −$32.400 | -13.0 % | -50.6 % a 22.8 % | −$46.700 (sin 2026-12-19) | −$43.600 | 0.2443 / 0.2433 | 1 (4.0 %) | {'no_jugo': 2, 'pendiente': 1} |
| v2: Buena/Limpia, una por partido | observada | 25 | 48.0 % | −$32.400 | -13.0 % | -50.6 % a 22.8 % | −$46.700 (sin 2026-12-19) | −$43.600 | 0.2443 / 0.2433 | 1 (4.0 %) |  |
| v2: una por jugador y estadística, ventaja + | todas | 308 | 53.2 % | +$276.200 | 9.0 % | -8.3 % a 27.9 % | +$136.000 (sin 2026-12-13) | +$119.400 | 0.2317 / 0.2351 | 8 (2.6 %) | {'no_jugo': 6, 'pendiente': 9} |
| v2: una por jugador y estadística, ventaja + | estimada | 166 | 48.8 % | +$180.900 | 10.9 % | -12.9 % a 38.8 % | +$49.900 (sin 2026-12-13) | +$49.700 | 0.2293 / 0.2347 | 2 (1.2 %) |  |
| v2: una por jugador y estadística, ventaja + | observada | 142 | 58.5 % | +$95.300 | 6.7 % | -9.3 % a 23.3 % | +$55.700 (sin 2026-12-12) | +$58.800 | 0.2346 / 0.2356 | 6 (4.2 %) |  |
| v2: extremo bajo > 0 | todas | 165 | 46.7 % | +$36.000 | 2.2 % | -19.1 % a 26.3 % | −$17.000 (sin 2026-12-13) | −$78.500 | 0.2158 / 0.2221 | 2 (1.2 %) | {'no_jugo': 4, 'por_verificar': 4, 'pendiente': 4} |
| v2: extremo bajo > 0 | estimada | 106 | 43.4 % | +$38.700 | 3.7 % | -23.9 % a 36.6 % | −$28.500 (sin 2026-12-13) | −$75.800 | 0.2039 / 0.2132 | 1 (0.9 %) |  |
| v2: extremo bajo > 0 | observada | 59 | 52.5 % | −$2.700 | -0.5 % | -24.6 % a 26.0 % | −$74.400 (sin 2026-12-12) | −$31.200 | 0.2372 / 0.2382 | 1 (1.7 %) |  |

Ref. externa: «observada» = 2+ casas con los dos lados; «estimada» = el lado que falta se reconstruye con un margen supuesto. La cuota de Betano es siempre la capturada al registrar; no se verificó si se podía tomar a ese precio.
