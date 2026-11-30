# Cuotas Betano Chile

Descarga cuotas de Betano Chile (vía Apify) y las guarda en `data/`.

- **Automático:** 09:00 y 17:00 (hora Chile), mercados principales de las ligas en `config.json`.
- **Manual (desde el teléfono):** pestaña *Actions → Cuotas Betano → Run workflow*.
  - `busqueda`: equipos o partidos, ej. `Colo-Colo, Arsenal` → trae todos los mercados (córners, tarjetas, remates, jugadores). Sé específico (`Liverpool - Sunderland` mejor que `Liverpool`): cada partido con todos los mercados cuesta ~US$0,012 de los US$5 gratis mensuales de Apify.
  - `ligas`: para cambiar las ligas solo en esa ejecución.
- **Resultados:** `data/ultimo.md` (legible) y `data/ultimo.json`; histórico en `data/AAAA-MM-DD/`.

Requiere el secreto `APIFY_TOKEN` en *Settings → Secrets and variables → Actions*.
