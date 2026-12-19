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
