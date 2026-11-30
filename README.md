# Cuotas Betano Chile

Descarga cuotas de Betano Chile (vía Apify) y las guarda en `data/`. Se ejecuta a pedido.

## Cómo pedir cuotas
- **Desde el chat con Claude:** "dame el fútbol de hoy", "la NBA de esta noche", "tenis de hoy",
  "todos los mercados del Colo-Colo - Cobreloa". Claude lanza la descarga, lee el resultado y analiza.
- **A mano (teléfono):** pestaña *Actions → Cuotas Betano → Run workflow*.
  - `deporte`: `futbol`, `nba`, `basket`, `tenis` (u otro en inglés: `volleyball`, `ice-hockey`...).
  - `horas`: 3, 12 o 24.
  - `busqueda`: partidos, equipos o jugadores → trae **todos** los mercados (córners, tarjetas, remates, jugadores).
    Sé específico: cada partido completo cuesta ~US$0,012 de los US$5 gratis mensuales de Apify.
  - `ligas`: para cambiar las ligas solo en esa ejecución.

## Resultados
- `data/ultimo_<deporte>.md` / `.json`: la última descarga de cada deporte.
- `data/ultimo.md` / `.json`: la última descarga de cualquier deporte.
- Histórico en `data/AAAA-MM-DD/`.

Ligas por defecto en `config.json`. Requiere el secreto `APIFY_TOKEN`.
