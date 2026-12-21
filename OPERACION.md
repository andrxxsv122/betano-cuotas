# Operación de la rama `nba-exp` (manual; sin automatizaciones nuevas)

Todo se ejecuta a pedido desde una sesión de Análisis Deportivo. No hay tareas programadas ni flujos de Actions en
esta rama. El espejo y los modelos no llaman a ninguna API: leen git público y archivos locales.

## Preparación (una vez por sesión)
```bash
git clone --depth 1 --branch nba-exp https://github.com/andrxxsv122/betano-cuotas nba-exp
git clone --depth 1 --no-single-branch https://github.com/andrxxsv122/betano-cuotas fuente   # solo lectura
git -C fuente fetch --depth 5 origin prop-lab main
```

## 1. Copias propias (antes de cada corte y al día siguiente)
```bash
python3 -B herramientas/espejo.py ../fuente prop-lab origin/prop-lab
python3 -B herramientas/espejo.py ../fuente main origin/main
```

## 2. Corte común (después de la corrida diaria de Prop Lab y antes del primer partido)
```bash
python3 -B herramientas/cortes.py comun_1645 datos/prop_lab/betano/AAAA-MM-DD/HHMM_nba_completo.json.gz
python3 -B modelos/m2/correr_m2.py corte-XXXXXXXXXXXXXXXX
python3 -B modelos/exp2/correr_exp2.py corte-XXXXXXXXXXXXXXXX
```
Límite conocido: la captura diaria de Prop Lab trae como máximo 6 partidos (`max_partidos_completo`). Los partidos
que falten no tienen corte común ese día; no se rellenan con otro corte.

### Tarea programada diaria (autorizada el 21/12/2026, 16:55 Chile)
Ejecuta `herramientas/tarea_corte_comun.py` sobre un clon de solo lectura de `prop-lab`. Espera la marca diaria de
Prop Lab (`ok`/`sin_partidos`) en tandas de 9 min hasta las 18:15 (cubre los reintentos 17:05 y 17:25 y el respaldo
de las 17:40); a las 18:15 corre con `--final` y deja `no_disponible` si no hubo captura. Con marca `ok`: copia
propia de la foto diaria, liquidación de M2/EXP 2/v1.3 con los box scores ya publicados, registro del corte
`comun_1645`, M2 y EXP 2. Todo queda en `registros/tareas_corte_comun.csv` (cobertura, exclusiones, errores,
motivos). Una ejecución terminal por día; repetirla da `ya_hecho`. Sube a `nba-exp` sin forzar; si el push choca,
vuelve a la versión remota y repite (los registros rechazan IDs repetidos). No llama a Apify ni a The Odds API, no
dispara flujos y no escribe en `prop-lab` ni en `main`. Prueba sin red: `python3 -B tests/test_tarea.py`.

Estado: protocolo `EXP2-piloto-1.0` aprobado provisionalmente el 21/12/2026 solo para validación prospectiva.
Coeficientes de M2 y de EXP 2 congelados durante la primera etapa. Sin superioridad antes de 30 fechas y 300 partidos
con los intervalos establecidos. Evaluador conjunto y nuevas variables: no implementados.

## 3. Corte de análisis (cuando se pide un análisis)
Lanzar `cuotas.yml` como hasta ahora (lotes de ≤ 6 partidos), copiar con el espejo de `main`, registrar cada archivo
como `analisis` y correr M2 y EXP 2. Las predicciones del motor de producción de esa sesión se registran con
`modelos/v13/registrar_v13.py <id_corte> <predicciones.csv>` antes del inicio.

## 4. Liquidación (al día siguiente)
```bash
python3 -B herramientas/espejo.py ../fuente prop-lab origin/prop-lab      # nueva instantánea de box scores
python3 -B herramientas/liquidar.py m2 ; python3 -B herramientas/liquidar.py exp2 ; python3 -B herramientas/liquidar.py v13
```

## 5. Cierre
```bash
python3 -B herramientas/verificar.py && python3 -B tests/test_nba_exp.py
git add -A && git commit -m "NBA EXP: <qué>" && git push origin nba-exp      # sin forzar, nunca a otra rama
```

## Costos
- Espejo, cortes, M2, EXP 2, liquidación y verificación: 0 créditos de API (solo lectura de git y cómputo local).
- Corte de análisis: el mismo gasto de Apify que ya existía al pedir un análisis (~US$0,012 por partido completo),
  con el token compartido del repositorio. Esta rama no agrega llamadas.

## Reversión
La rama es independiente: borrarla o dejar de usarla no afecta `main`, `prop-lab` ni sus automatizaciones.
Los registros nunca se reescriben; un error se corrige con una fila nueva y su motivo, no editando filas.
