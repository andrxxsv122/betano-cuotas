# Reloj externo en Cloudflare (gratis) — instrucciones

El reloj solo avisa la hora a GitHub. No tiene datos, modelo ni claves de Apify o The Odds API.
**No pegues el token en ningún chat, archivo ni issue.** Solo va en el campo secreto de Cloudflare.

## 1. Token de GitHub con el permiso mínimo
1. GitHub → foto de perfil → **Settings** → **Developer settings** → **Personal access tokens** → **Fine-grained tokens** → **Generate new token**.
2. Nombre: `prop-lab-reloj`. Vencimiento: hasta el fin de la temporada, si te lo permite. Anota la fecha.
3. **Repository access** → **Only select repositories** → `betano-cuotas`.
4. **Permissions** → **Repository permissions** → **Actions: Read and write**. "Metadata: Read-only" se agrega sola. Nada más.
5. **Generate token** y cópialo.

Qué puede hacer: lanzar, cancelar o desactivar flujos de ese repositorio. Qué no puede: leer secretos, cambiar código o datos, ni ver otros repositorios.

## 2. Worker
Los nombres de los menús pueden variar un poco.
1. Crea una cuenta gratuita en `dash.cloudflare.com`. No hace falta dominio ni tarjeta.
2. **Workers & Pages** → **Create** → **Worker** → nombre `prop-lab-reloj` → **Deploy**.
3. **Edit code** → borra todo → pega el contenido de `cloudflare/worker.js` → **Deploy**.
4. **Settings** → **Variables and Secrets**:
   - tipo **Secret**, nombre `GITHUB_TOKEN`, valor: el token.
   - tipo **Text**, nombre `MODO`, valor `simulacion`.
5. **Settings** → **Triggers** → **Cron Triggers** → **Add** → `5-55/10 * * * *`.
6. Activa los registros en **Observability** (o **Logs**).

## 3. Comprobación
- **No lo actives antes de que el archivo nuevo esté en `main`**: el actual no reconoce la tarea `auto` y responde 422.
- En modo `simulacion`, en la pestaña **Actions** del repositorio aparecen ejecuciones "Prop Lab · cloudflare · auto · simulación". No gastan créditos ni escriben.
- Tras 24 h correctas, cambia `MODO` a `activo`.

| Error en el registro | Causa |
|---|---|
| 401 | Token vencido o mal copiado |
| 403 o 404 | Falta el permiso Actions o el repositorio |
| 422 | `main` todavía tiene el archivo antiguo |

## 4. Límites y apagado
- Hace 144 activaciones al día y solo 67 llaman a GitHub. El plan gratuito permite 100.000 solicitudes diarias y 5 cron.
- Para apagarlo: borra el Cron Trigger. El horario de GitHub y la guardia siguen funcionando.
- El auditor avisa si el reloj lleva 24 h en silencio.
