# Reporte Prop Lab — 2026-12-20T19:00-03:00

_Resultados SIMULADOS a importe fijo por fila. No son apuestas reales ni recomendaciones._ Monto simulado: $10.000 por fila.

Registro: 29104 filas; estados {'liquidada': 28244, 'por_verificar': 466, 'no_jugo': 394}. v2: {'liquidada': 20300, 'no_jugo': 351, 'por_verificar': 389}.

| Cohorte | Ref. externa | n liq. | Acierto | Neto simulado | ROI | IC 95 % (partido) | Sin mejor día | Sin mejor partido | Brier mercado sin margen / Betano (mismas filas) | CLV n (cob.) | Fuera del denominador |
|---|---|---|---|---|---|---|---|---|---|---|---|
| v2: todas | todas | 20300 | 37.8 % | −$35.950.700 | -17.7 % | -20.8 % a -14.8 % | −$34.847.800 (sin 2026-12-11) | −$36.514.300 | 0.2006 / 0.2027 | 173 (0.9 %) | {'no_jugo': 351, 'por_verificar': 389} |
| v2: todas | estimada | 7603 | 33.2 % | −$12.278.600 | -16.1 % | -22.0 % a -10.2 % | −$12.411.500 (sin 2026-12-13) | −$12.980.700 | 0.1775 / 0.1794 | 83 (1.1 %) |  |
| v2: todas | observada | 3931 | 49.8 % | −$2.943.200 | -7.5 % | -8.7 % a -6.2 % | −$2.837.600 (sin 2026-12-11) | −$2.946.900 | 0.2451 / 0.2477 | 87 (2.2 %) |  |
| v2: todas | sin referencia | 8766 | 36.5 % | −$20.728.900 | -23.6 % | -26.7 % a -20.6 % | −$20.178.500 (sin 2026-12-11) | −$20.646.800 | – / – | 3 (0.0 %) |  |
| v2: con precio justo | todas | 11534 | 38.8 % | −$15.221.800 | -13.2 % | -17.4 % a -9.2 % | −$15.146.700 (sin 2026-12-13) | −$15.896.400 | 0.2006 / 0.2027 | 170 (1.5 %) | {'no_jugo': 192, 'por_verificar': 205} |
| v2: con precio justo | estimada | 7603 | 33.2 % | −$12.278.600 | -16.1 % | -22.0 % a -10.2 % | −$12.411.500 (sin 2026-12-13) | −$12.980.700 | 0.1775 / 0.1794 | 83 (1.1 %) |  |
| v2: con precio justo | observada | 3931 | 49.8 % | −$2.943.200 | -7.5 % | -8.7 % a -6.2 % | −$2.837.600 (sin 2026-12-11) | −$2.946.900 | 0.2451 / 0.2477 | 87 (2.2 %) |  |
| v2: Valor | todas | 0 | – | – | – | – | – | – | – | – | {} |
| v2: Buena | todas | 9 | 66.7 % | +$13.600 | 15.1 % | -33.2 % a 69.0 % | −$6.900 (sin 2026-12-14) | +$5.800 | 0.2045 / 0.2084 | 0 (0.0 %) | {'no_jugo': 1} |
| v2: Buena | observada | 9 | 66.7 % | +$13.600 | 15.1 % | -33.2 % a 69.0 % | −$6.900 (sin 2026-12-14) | +$5.800 | 0.2045 / 0.2084 | 0 (0.0 %) |  |
| v2: Limpia | todas | 35 | 54.3 % | −$14.800 | -4.2 % | -37.1 % a 31.3 % | −$43.000 (sin 2026-12-19) | −$36.700 | 0.2356 / 0.2335 | 2 (5.7 %) | {'no_jugo': 1} |
| v2: Limpia | observada | 35 | 54.3 % | −$14.800 | -4.2 % | -37.1 % a 31.3 % | −$43.000 (sin 2026-12-19) | −$36.700 | 0.2356 / 0.2335 | 2 (5.7 %) |  |
| v2: Buena/Limpia, una por partido | todas | 21 | 42.9 % | −$52.400 | -25.0 % | -59.2 % a 14.6 % | −$66.700 (sin 2026-12-19) | −$61.900 | 0.2429 / 0.2397 | 1 (4.8 %) | {'no_jugo': 2} |
| v2: Buena/Limpia, una por partido | observada | 21 | 42.9 % | −$52.400 | -25.0 % | -59.2 % a 14.6 % | −$66.700 (sin 2026-12-19) | −$61.900 | 0.2429 / 0.2397 | 1 (4.8 %) |  |
| v2: una por jugador y estadística, ventaja + | todas | 260 | 51.5 % | +$152.600 | 5.9 % | -14.0 % a 28.3 % | +$12.400 (sin 2026-12-13) | −$4.200 | 0.2321 / 0.2323 | 8 (3.1 %) | {'no_jugo': 6} |
| v2: una por jugador y estadística, ventaja + | estimada | 139 | 46.8 % | +$116.900 | 8.4 % | -19.2 % a 41.7 % | −$14.100 (sin 2026-12-13) | −$14.300 | 0.2329 / 0.2328 | 2 (1.4 %) |  |
| v2: una por jugador y estadística, ventaja + | observada | 121 | 57.0 % | +$35.700 | 3.0 % | -14.5 % a 21.9 % | −$3.900 (sin 2026-12-12) | −$800 | 0.2313 / 0.2318 | 6 (5.0 %) |  |
| v2: extremo bajo > 0 | todas | 144 | 43.1 % | −$45.700 | -3.2 % | -26.4 % a 24.9 % | −$98.700 (sin 2026-12-13) | −$160.200 | 0.2189 / 0.2188 | 2 (1.4 %) | {'no_jugo': 4, 'por_verificar': 4} |
| v2: extremo bajo > 0 | estimada | 91 | 37.4 % | −$45.900 | -5.0 % | -36.5 % a 33.4 % | −$113.100 (sin 2026-12-13) | −$160.400 | 0.2087 / 0.2082 | 1 (1.1 %) |  |
| v2: extremo bajo > 0 | observada | 53 | 52.8 % | +$200 | 0.0 % | -27.2 % a 29.0 % | −$71.500 (sin 2026-12-12) | −$28.300 | 0.2364 / 0.2371 | 1 (1.9 %) |  |

Ref. externa: «observada» = 2+ casas con los dos lados; «estimada» = el lado que falta se reconstruye con un margen supuesto. La cuota de Betano es siempre la capturada al registrar; no se verificó si se podía tomar a ese precio.
