# Guía de uso · M2 NBA experimental
1. **Entrenar** con fechas cerradas: `m2.ajustar(A, 'AAAA-MM-DD')` usa solo fechas < corte. `A` = auditoría con columnas fecha_us, juego, jugador, mercado, tipo, lado, linea, cuota, mercado_aj, jugo, resultado, noest_ceros y noest_ceros_rol.
2. **Leer un corte Betano**: `m2.lineas_de_captura(ruta_json)` (descarta virtuales, calcula el mercado ajustado y guarda la fuente con su SHA-256).
3. **Predecir**: `m2.predecir(modelo, L)` → p_m2 por fila (Menos = 1 − Más) y dif_m2 = p_m2 − 1/cuota.
4. **Registrar antes del inicio**: `registro.agregar('registro/predicciones_m2.csv', filas)`. Rechaza filas tardías, IDs repetidos y columnas de resultado. `registro.verificar(ruta)` comprueba la cadena de hashes.
5. **Evaluar después** (fechas > 19/12): unir los resultados del box score final en una tabla aparte y llamar a `evaluar.evaluar(T)`, con las columnas gid, fecha, tipo, tipo_ref, lado, cuota, p_m2, mercado_aj_lado, resultado y, opcionalmente, p_m1.
6. **Pruebas**: `python3 tests/test_m2.py` debe dar 13/13.
M2 no produce recomendaciones. Una diferencia p_m2 − 1/cuota es solo investigación.
