# Prop Lab NBA — restauración y operación (19/12/2026)

## Qué cambió el 19/12/2026 (sin tocar las reglas v2 ni los datos antiguos)
| Archivo | Cambio |
|---|---|
| `scripts/reglas.py` | **Fuente única** de alarmas, clase, versión de reglas, tipo de referencia (observada/estimada) y texto del juez. Copia exacta de la lógica v2: probado contra las 1.882 filas registradas el 19/12 (0 diferencias) y contra todas las filas v2 (clase coherente con sus columnas). |
| `scripts/motor.py` | Guarda `clase`, `alarmas`, `reglas` y `ref_tipo` en cada prop de `data/motor/ultimo.json`, más `reglas_texto`. |
| `scripts/registro.py` | Usa `reglas.py`; al registrar, aborta (código 2) si la clase del registro difiere de la del motor. Liquidación con **estados**: una fila faltante en ESPN queda `por_verificar` (ya no se anula); `no_jugo`, `empate`, `fallo_datos`, `pendiente`, `liquidada`. Columnas nuevas al final: `estado`, `motivo_estado`, `liquidado_en`, `version_liquidacion` (vacías en las filas antiguas). |
| `scripts/estados.py` | Lógica de estados y **vista derivada** para las filas antiguas (no las reescribe). |
| `scripts/reporte_diario.py` | Reporte determinista: denominadores, referencia observada vs estimada, neto simulado en CLP, sensibilidad al mejor día y al mejor partido, IC 95 % por partido, Brier contra el mercado y Betano en las mismas filas, cobertura de CLV. Escribe `data/registro/reporte.json` / `reporte.md` y se agrega a `resumen.json` (`reporte`, `estados`). |
| `scripts/verificar.py` | Comprueba que el registro de la versión base sigue intacto (pronósticos y resultados), que no hay claves duplicadas y que motor y registro tienen la misma clase. Paso `5b` del flujo diario. |
| `scripts/cierre_necesario.py` + `prop_lab_cierre.yml` | El cierre solo gasta (Apify y The Odds API) si hay Valor/Buena/Limpia sin cierre que empiezan en ≤ 150 min. Dos disparos seguidos no gastan dos veces. |
| `scripts/exportar_panel.py`, `panel/index.html` | El panel muestra la clase y alarmas congeladas del motor (ya no recalcula; existe "Limpia"), usa el texto único de reglas para el juez, y en "Registro" muestra el resultado SIMULADO en pesos con selector de monto, denominadores, referencia observada/estimada, sensibilidad y glosario. |
| `scripts/preparar_debates.py` | Toma reglas y alarmas de `reglas.py` y envía `clase_motor` al juez. |
| `tests/test_prop_lab.py` | 10 pruebas sin red: `python -m unittest discover -s tests -v`. |

## Cierre prepartido (CLV): cómo se activa
- **La rama por defecto del repo es `main`.** GitHub solo ejecuta `schedule:` desde la rama por defecto, así que el `schedule` agregado a `prop_lab_cierre.yml` en `prop-lab` **no dispara nada hoy**. No se tocó `main`.
- No existe ninguna tarea programada de cierre (revisado el 19/12: solo "Prop Lab NBA · Seguimiento diario" activa y "Prop Lab NBA diario" desactivada). No hay duplicados.
- Disparo externo, **20:40 y 22:40 hora de Chile** (cualquiera de las dos opciones):
  - Push del archivo disparador (funciona en ramas que no son la por defecto):
    ```bash
    git fetch --depth 1 origin prop-lab && git checkout -B prop-lab FETCH_HEAD
    date -u +%FT%TZ >> .github/ejecutar_cierre
    git add .github/ejecutar_cierre && git commit -m "Ejecutar cierre Prop Lab" && git push origin prop-lab
    ```
  - Con GitHub CLI: `gh workflow run prop_lab_cierre.yml --ref prop-lab -R andrxxsv122/betano-cuotas` (GitHub puede exigir que el flujo exista también en la rama por defecto; si responde 404, usar el push).
- Alternativa sin Claude: que el dueño copie `prop_lab_cierre.yml` a `main` (el `checkout` ya fija `ref: prop-lab`). Decisión del usuario.
- Costo: si no hay nada que cerrar, 0 créditos. Si hay, una corrida de Apify y ~6 créditos de The Odds API por partido elegido.

## Panel
El artefacto publicado sigue con su `index.html` anterior hasta que alguien lo republique. Con el `datos.json` nuevo funciona igual (ignora los campos nuevos). Para ver la clase congelada y la sección en pesos, publicar `panel/index.html` como `index.html` del artefacto (slug a093ee54-992c-4e40-a611-1e1e60ad69f2).

## Restaurar desde el ZIP
1. `repo_prop_lab/` es la rama completa sin `.git`. Para volver a un repo: clonar `andrxxsv122/betano-cuotas`, `git checkout prop-lab` y copiar encima el contenido, o crear una rama nueva con él.
2. Secretos de GitHub Actions (no están en archivos): `APIFY_TOKEN`, `ODDS_API_KEY`.
3. Verificar: `python -m unittest discover -s tests -v` y `python scripts/verificar.py HEAD`.
4. Volver al código anterior: `git revert <commit del 19/12>`. Los datos no dependen del commit: las columnas nuevas quedan vacías en filas antiguas y el código viejo las ignora.

## Cierre v2 (desde el 21/12/2026) — cambio de metodología de captura
Autorizado por el usuario el 21/12/2026 (opción A: un único archivo de flujo en `main`). No cambia el motor, los
bots, las reglas v2, los umbrales, la calibración ni el historial de pronósticos o resultados.

**Qué cambia en la captura**
| | Método anterior (v1, 15/12) | Cierre v2 (21/12) |
|---|---|---|
| Disparo | Push manual o tarea de Claude a las 20:40 y 22:40 | `main:.github/workflows/prop_lab_cierre_programado.yml`, cada 5 min de 16:02 a 02:57, hora America/Santiago (`timezone:` de GitHub) |
| Qué partidos | Con Valor/Buena/Limpia que empiezan en ≤ 150 min | Con Valor/Buena/Limpia que empiezan en 10–30 min (compuerta, sin red) |
| Qué se guarda como cierre | La cuota de esa corrida (podía ser 150 min antes) | Solo si la cuota de Betano se tomó **5–30 min antes** del inicio (objetivo 15–30 = `objetivo`; 5–15 = `tardia`). Nunca en el inicio o después (tampoco si Betano marca el partido en vivo). Fuera de eso se rechaza y queda en el log. |
| Hora | No se guardaba | `cierre_capturado` (fin de la descarga de Betano), `cierre_min_antes`, `cierre_ref_min_antes`, `cierre_calidad`, `cierre_metodo = cierre-v2-2026-12-21` |
| CLV | Con la referencia de esa corrida | Solo si la referencia es de esta misma corrida y anterior al inicio; si no, se guarda la cuota sin CLV |
| Repetición | Podía bajar dos veces si había dos disparos | Un intento por partido (`data/registro/cierres_log.csv`), aunque falle después de gastar |
| Archivos "último" | El cierre pisaba `data/motor/ultimo.json` y `data/ultimo_nba.json` | Se respaldan y se restauran: la foto diaria no cambia. Las copias con hora quedan en `data/AAAA-MM-DD/` y `data/motor/AAAA-MM-DD/`. |

- **Histórico:** las filas del 15/12 con `cuota_cierre` y `cierre_metodo` vacío son del método v1 (ventana de 150 min, sin hora). No se tocan ni se reconstruyen. `resumen.json` separa `clv_v1` y `clv_v2`, y `reporte.json` agrega `clv_v2` por cohorte. **No se deben mezclar al juzgar.**
- **Límite estructural:** un partido que empieza antes de que termine la corrida diaria (~16:50) no puede tener cierre, porque sus props todavía no están registradas. GitHub puede atrasar el cron 5–20 min; con revisión cada 5 min y compuerta de 10–30 min hay unas 4 oportunidades por partido. Si GitHub se atrasa más, la captura cae como `tardia` o se rechaza.
- **Créditos:** se usa el último saldo conocido en `data/referencia/**`. Solo procede si después de ~6 créditos por partido quedan al menos 20. Sin saldo verificable, se omite con un aviso. No compra nada.
- **Fallos:** cualquier error real (Apify, The Odds API, motor, registro, `verificar.py`, push) deja la ejecución **en rojo** en Actions. Un cierre omitido por diseño (reserva, interruptor, ventana) sale en verde con un aviso amarillo.

**Operación**
- Interruptor: `.github/cierre_automatico` en prop-lab, con `activo` o `pausado`. Lo leen el flujo programado y el respaldo manual. Si falta el archivo, se considera `pausado`.
- Respaldo manual (misma lógica): agregar una línea a `.github/ejecutar_cierre` en prop-lab.
- Prueba sin créditos: cualquier cambio del archivo en `main` corre las pruebas y una simulación con la hora 20/12 19:35. Un commit con `[prueba-fallo]` corre además un paso que debe fallar sin llamar a la API.

**Reversión**
1. Inmediata, sin tocar `main`: `echo pausado > .github/cierre_automatico`, commit y push a prop-lab. Desde la siguiente revisión no se captura nada.
2. Quitar el disparo: borrar `.github/workflows/prop_lab_cierre_programado.yml` de `main` (o desactivar el flujo en la pestaña Actions).
3. Volver al método v1: `git revert` del commit del 21/12 en prop-lab. Las columnas nuevas quedan vacías en las filas nuevas y el código anterior las ignora. Reactivar las tareas de Claude pausadas.

## Automatización completa en GitHub Actions (desde el 21/12/2026)
Autorizada por el usuario el 21/12/2026. No cambia el motor, los bots, los criterios de selección, los umbrales, la
calibración ni el historial.

**Respaldo previo (ramas, porque el proxy no permite etiquetas):** `respaldo-2026-12-21-prop-lab-antes` (2089b3e),
`respaldo-2026-12-21-main-antes` (09eb92d) y `respaldo-2026-12-21-prop-lab-cierre-v2` (7e80e13). Huella del registro
antes de los cambios: `props.csv` sha256 `cb89c7d3…a7148e` (31.762 filas).

| Qué | Quién | Cuándo (America/Santiago) | Dónde |
|---|---|---|---|
| Datos del día: Betano, ESPN, liquidación, lesiones, referencia, backtest, motor, registro, verificación, marca | GitHub Actions | 16:45; reintentos 17:05 y 17:25 | `main:prop_lab_cierre_programado.yml` → `prop-lab:prop_lab.yml` |
| Cierre (CLV) | GitHub Actions | Cada 5 min, 16:02–02:57 | → `prop-lab:prop_lab_cierre.yml` |
| Debates, bots, panel, bitácora e interpretación | Tarea de Claude "Prop Lab NBA · Análisis diario" | 17:08 (espera la marca del día) | — |
| Vigilancia y respaldo del cierre | Tarea de Claude "Prop Lab NBA · Vigía de cierre" | 19:40, 20:40 y 21:40 | — |

**Protecciones**
- **Una corrida completa por día:** `data/registro/corridas_diarias.csv`, con estado `ok`, `sin_partidos` o `incompleta`. Los reintentos y el respaldo se saltan sin consultas externas si ya hay una `ok` o `sin_partidos`. La segunda corrida pedida por el usuario se lanza con un push a `.github/ejecutar_prop_lab` cuya línea contenga "forzar".
- **Registros incompletos:** `corrida_diaria.py cerrar` deja la ejecución en rojo si el motor o la foto de Betano no son de hoy, si Betano trae partidos y no se registró nada, si Betano viene vacío y The Odds API lista partidos, o si `resumen.json` no tiene reporte ni estados.
- **Concurrencia:** la diaria y la captura de cierre comparten el grupo `cuotas` a nivel de job, así que nunca escriben el registro a la vez. La compuerta del cierre queda fuera del grupo.
- **Reintentos:** Apify y ESPN, hasta 3 veces dentro del paso. The Odds API no se reintenta dentro del paso, para no gastar dos veces. La diaria se reintenta por horario (17:05 y 17:25). El cierre se reintenta en la siguiente revisión solo si falló antes de gastar créditos. El push, hasta 3 veces.
- **Créditos:** la cobertura no se reduce para ahorrar (las alternativas siguen activas). Con saldo menor a 150, la corrida avisa en amarillo. Con menos de 20, la diaria falla en rojo antes de gastar. No se compra nada.
- **Respaldo si GitHub Actions falla:** la tarea de análisis espera la marca hasta las 17:40. Si no hay corrida en curso, hace push a `.github/ejecutar_prop_lab` (mismo flujo y mismas protecciones) y espera otros 20 min. Si aun así falla, avisa y no publica. La vigía de cierre revisa que el horario de GitHub haya corrido en los últimos 25 min. Si no, empuja `.github/ejecutar_cierre` (misma compuerta) y avisa.

**Reversión**
1. Cierre: `echo pausado > .github/cierre_automatico` en prop-lab.
2. Horarios de GitHub: borrar `main:.github/workflows/prop_lab_cierre_programado.yml`, o desactivarlo en Actions. Los flujos de prop-lab siguen funcionando por push.
3. Volver a la operación con Claude: reactivar la tarea pausada "Prop Lab NBA · Seguimiento diario" (`trig_01EPQvkzJBVYuuYfXDBWUwF7`), que empuja `.github/ejecutar_prop_lab`, y pausar "Análisis diario".
4. Código: restaurar las ramas de respaldo indicadas arriba (`git checkout respaldo-… -- .github scripts tests`). Los datos no dependen del código: las columnas y archivos nuevos (`cierres_log.csv`, `corridas_diarias.csv`, `cierre_*`) son aditivos y el código anterior los ignora.

## Datos aditivos (desde el 21/12/2026)
No cambian reglas, modelo, filtros, horarios, stakes ni automatizaciones. Ningún archivo existente cambia de formato.
- **Historial de lesiones:** `lesiones_espn.py` sigue escribiendo `data/lesiones/ultimo.json` y además guarda `data/lesiones/AAAA-MM-DD/HHMM.json` (hora de Chile), con lo que se sabía a esa hora.
- **Tiros y faltas de ESPN:** en un archivo aparte, `data/estadisticas/jugadores_partidos_tiros.csv` (fgm, fga, tpm, tpa, ftm, fta, pf, no_jugo; mismo `partido_id` y `jugador_id`). `jugadores_partidos.csv`, que leen el motor, el registro y el backtest, no cambia, y `triples` sigue siendo triples anotados. Los partidos nuevos salen de la misma descarga, sin consultas extra. Los anteriores se rellenan una sola vez con consultas gratuitas a ESPN (`RELLENAR_TIROS=0` lo apaga; `RELLENO_MAX` limita cuántos por corrida). Control: `tiros_guardados.json`. El script es idempotente: un partido que ya tiene filas en el CSV no se vuelve a escribir, aunque se reintente.
- **Cobertura de props por partido:** `scripts/cobertura_props.py`, que llama la comprobación final de la diaria. Mide por partido los mercados de jugador en Betano, los que usa el motor (el mapa se lee de `motor.py`, sin modificarlo), las props del motor, las filas registradas y las casas de The Odds API. Alertas, solo como aviso amarillo: `sin_mercados_jugador_soportados`, `mercados_jugador_bajos`, `sin_registro` y `sin_referencia`. Se guardan en `data/cobertura/AAAA-MM-DD/HHMM.json` y `data/cobertura/alertas.csv`. La marca diaria agrega `alertas_cobertura`. Caso de prueba: MIL–GSW del 20/12 (9 mercados de jugador, ninguno soportado, 0 props).
- **Reversión:** `git checkout respaldo-2026-12-21-prop-lab-cierre-v2 -- scripts/lesiones_espn.py scripts/estadisticas_espn.py scripts/corrida_diaria.py` y borrar `scripts/cobertura_props.py`. Los archivos nuevos de datos se pueden conservar o borrar sin afectar a nada.

## Operación autónoma con planes gratuitos (desde el 22/12/2026)
Autorizada por el usuario el 22/12/2026. No cambia motor, filtros, reglas, stakes, históricos ni protocolos: `scripts/congelado.py` guarda sus huellas y bloquea la corrida si cambian.

**Relojes (cualquiera basta; repetidos no duplican):** 1) Cloudflare cada 10 min (`cloudflare/`); 2) horario de GitHub, que si llega entre las 14:30 y las 16:45 espera hasta la hora; 3) guardia de cierres, que lanza la propia diaria. Todos piden `tarea=auto` y `scripts/despachador.py` decide según el estado guardado.

| Tarea | Cuándo (Chile) | Costo | Si falla |
|---|---|---|---|
| Diaria | 16:45 | Apify y The Odds API, según cupo | Hasta 4 intentos, separados por 20 min; no vuelve a pagar lo bajado hace menos de 60 min |
| Cierre | 10–30 min antes de cada partido con selección | 1 partido de Apify y 1 crédito por mercado con selección | La revisión siguiente lo reintenta si no gastó |
| Liquidación | 05:00 y 09:00 | Gratis (ESPN) | 3 intentos por turno; un turno atrasado se recupera hasta las 16:40 |
| Lesiones (historial) | 12:00 y 19:30 | Gratis | Igual; no pisan `ultimo.json` |
| Auditor | 09:30, 17:45 y 23:30 | Gratis | `data/operacion/ESTADO.md`, `data/bitacora/` y un único issue |

**Cupos (`scripts/presupuesto.py`):** lee el uso real de Apify y el saldo de The Odds API (consultas gratis) y los reparte entre las jornadas que quedan. Los 9 mercados por partido no se recortan: sin las líneas alternativas solo 39 de 83 selecciones quedaban idénticas (07–21/12). Si no alcanza, un sorteo reproducible (`sha256` de fecha y equipos), fijado antes de ver cuotas, elige qué partidos reciben referencia. Queda en `seleccion` del archivo de referencia.

**Modo parcial:** sin The Odds API se registran las filas sin referencia y el cierre guarda la cuota sin CLV. Sin Apify siguen estadísticas, liquidación, lesiones y auditoría. Nunca se usa la referencia de otro día.

**Contrato con NBA EXP (no romper):** nombres y columnas de `corridas_diarias.csv`; `estado` solo `ok`, `sin_partidos` o `incompleta`; `partidos_betano` igual al número de partidos de `data/ultimo_nba.json`; copia idéntica en `data/AAAA-MM-DD/HHMM_nba_completo.json`; `eventos_api_12h` en la referencia. La calidad de la cobertura va en `detalle` y en `data/operacion/cobertura_diaria.csv`.

**Privacidad:** todo commit automático pasa por `scripts/guardar.sh` → `scripts/privacidad.py`, que saca del commit los archivos con correos, claves o datos de cuenta y deja la ejecución en rojo sin mostrar el valor.

**Pruebas:** `python -m unittest discover -s tests`, `cd cloudflare && node --test`, `python tests/ensayo_completo.py normal|sin_odds|sin_apify`.

**Reversión:** 1) borrar el Cron Trigger de Cloudflare; 2) volver `main` a `df5aeee`; 3) en prop-lab, `git revert` de la fusión. Los archivos nuevos de `data/operacion` y `data/bitacora` se pueden conservar.

**Commits para revertir (22/12/2026):** antes de la fusión, prop-lab `27eb783b203be920c1e43b5aaf62052acabe0e27` y main `df5aeee2687b2e88ced3b40d1ef171b2b190cdcf`. En prop-lab: `git revert -m 1 <commit de fusión>` (conserva los datos posteriores; no usar reset). En main: `git checkout df5aeee -- .github/workflows/prop_lab_cierre_programado.yml` y commit. Primero main, después prop-lab.
