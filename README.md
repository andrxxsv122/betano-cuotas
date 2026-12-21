# NBA EXP · rama `nba-exp` (Análisis Deportivo)

Infraestructura independiente de los modelos NBA de Análisis Deportivo: paquetes restaurados, registros por
predicción, liquidaciones separadas y copias propias de datos originales. **Rama huérfana: no comparte historia con
`main` ni con `prop-lab`, no contiene flujos de GitHub Actions y no escribe en ninguna otra rama.**

| Sistema | Estado | Código | Registro de predicciones | Liquidaciones |
|---|---|---|---|---|
| NBA v1.3 (producción, control 2.2) | Se ejecuta en la sesión de análisis; aquí solo se registra | `paquetes/auditoria_2026-12-20/…/motor_congelado/` (congelado 20/12) · `modelos/v13/registrar_v13.py` | `registros/v13/predicciones_v13.csv` | `liquidaciones/v13/` |
| M2 (`M2-exp-1.0`, experimental) | Protocolo congelado 19/12 (`3e9e2eb7…`) | `paquetes/final_v2_2_m2/FINAL/m2/` sin cambios · `modelos/m2/correr_m2.py` | `registros/m2/predicciones_m2.csv` (continúa la cadena del 19/12) | `liquidaciones/m2/` |
| NBA EXP 2 (`EXP2-piloto-1.0`, experimental) | Protocolo congelado 21/12 (`modelos/exp2/PROTOCOLO_EXP2.md`) | `modelos/exp2/exp2.py` + `modelo_exp2_congelado.json` | `registros/exp2/predicciones_exp2.csv` | `liquidaciones/exp2/` |

Ninguno de los tres produce recomendaciones en esta rama. M2 y NBA EXP 2 son exclusivamente experimentales.

## Reglas de independencia
1. Entradas permitidas: precios de Betano (copias propias de las capturas), box scores, tiros y lesiones de ESPN.
2. **Prohibido usar como entrada** cualquier predicción, probabilidad, clase, alarma, filtro, registro, liquidación o
   resultado derivado de Prop Lab (`data/motor`, `data/registro`, `data/backtest`, `data/debates`, `panel`). El espejo
   no los copia y `verificar.py` falla si aparecen.
3. Prop Lab se lee solo por `git fetch` público, sin credenciales; esta rama nunca escribe en `prop-lab` ni en `main`.
4. Nada se registra después del inicio de un partido: los registros rechazan cortes y filas tardías por reloj real.
5. Los registros solo agregan filas (cadena SHA-256). Los resultados nunca van en los registros de predicción.

## Dos cortes
| Tipo | Origen | Uso |
|---|---|---|
| `comun_1645` | Captura diaria de Prop Lab (rama `prop-lab`, ~16:45 Chile), copia propia | Corte común para evaluar los sistemas sobre las mismas líneas |
| `analisis` | Captura pedida por Análisis Deportivo (`cuotas.yml` de `main`, manual), copia propia | Análisis de producción cuando se solicita |

Cada corte se registra en `registros/cortes.csv` con su huella, hora, partidos y selecciones (`herramientas/cortes.py`).

## Carpetas
- `paquetes/`: los cuatro paquetes recuperados, byte a byte, con sus manifiestos (`ORIGEN.csv`, `EXCLUIDOS.csv`) y la procedencia de Fase 1 (`PROCEDENCIA_FASE1.md`).
- `datos/`: copias propias comprimidas (gzip determinista; la huella registrada es la del original) y `espejo_log.csv`.
  `datos/prop_lab/` (capturas Betano, cuotas crudas de The Odds API, box scores, tiros, lesiones) · `datos/main/` (capturas Betano de análisis).
- `registros/`, `liquidaciones/`, `modelos/`, `herramientas/`, `tests/`.

## Verificación
```bash
pip install numpy==2.5.3 pandas==3.0.5 scipy==1.18.1 scikit-learn==1.9.1
python3 -B herramientas/verificar.py      # paquetes, protocolos, cadenas, espejo
python3 -B tests/test_nba_exp.py          # 16 pruebas sin red (incluye las 13 de M2)
python3 -B tests/test_tarea.py            # 13 pruebas de la tarea diaria (origen git falso)
python3 -B tests/test_fase1.py            # 13 pruebas: preparar2.py, procedencia de M2 heredado, fuga temporal
```
Los `.pkl` de `paquetes/final_v2_2_m2/FINAL/nba_v2_2/codigo_19-12/` son parte del paquete verificado: no abrirlos con
código que no sea el del propio paquete.

Operación diaria y reversión: `OPERACION.md`.
