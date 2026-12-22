# Configurar el reloj de Prop Lab, paso a paso (gratis)

Tiempo aproximado: 20 minutos. No necesitas saber programar, ni dominio, ni tarjeta.
Cloudflare solo avisará la hora a GitHub. No recibe tus claves de Apify ni de The Odds API.

**Regla de oro:** el token no se pega en chats, correos, archivos ni issues. Va directo de GitHub a Cloudflare.
Los menús pueden cambiar un poco de nombre; entre paréntesis va la alternativa más común.

## Parte A. Crear el token en GitHub
1. Entra a https://github.com con tu cuenta.
2. Haz clic en tu foto, arriba a la derecha, y luego en **Settings**.
3. En el menú izquierdo, baja hasta el final y entra a **Developer settings**.
4. Abre **Personal access tokens** → **Fine-grained tokens** → **Generate new token**. GitHub puede pedirte tu contraseña.
5. Completa:
   - **Token name:** `prop-lab-reloj`
   - **Expiration:** elige **Custom** y pon el 30/06/2027. Anótalo en tu calendario una semana antes.
   - **Resource owner:** `andrxxsv122`
6. En **Repository access** marca **Only select repositories** y elige solo `betano-cuotas`.
7. En **Permissions** (Repository permissions) busca **Actions** y ponlo en **Read and write**. "Metadata: Read-only" aparece sola y es normal. No agregues nada más.
8. Revisa el resumen: debe decir 1 repositorio, Actions (lectura y escritura) y Metadata (lectura).
9. Pulsa **Generate token**. Verás un texto que empieza con `github_pat_`. GitHub lo muestra **una sola vez**: deja esa pestaña abierta hasta terminar la parte C.

## Parte B. Crear la cuenta y el Worker en Cloudflare
1. En otra pestaña entra a https://dash.cloudflare.com/sign-up y crea la cuenta con tu correo y una contraseña nueva.
2. Abre el correo de Cloudflare y confirma tu dirección.
3. Si te ofrece agregar un dominio o un plan de pago, sáltalo. El plan correcto es **Free**.
4. En el menú izquierdo entra a **Workers & Pages** (puede estar dentro de **Compute**).
5. Pulsa **Create application** (o **Create**) → **Create Worker** (o la plantilla **Hello World**).
6. Nombre: `prop-lab-reloj`. Pulsa **Deploy**. Si te pide elegir un subdominio `workers.dev`, pon cualquiera.
7. Pulsa **Edit code**. Se abre un editor con un código de ejemplo.
8. Haz clic dentro del código, selecciona todo (Ctrl+A) y bórralo.
9. Abre el archivo `worker.js`, copia **todo** y pégalo en el editor.
10. Pulsa **Deploy** arriba a la derecha y confirma.

La vista previa o la dirección `workers.dev` mostrarán un error. Es normal: este Worker no es una página web.

## Parte C. Guardar el token y el modo
1. Vuelve a la página de `prop-lab-reloj` → **Settings** → **Variables and Secrets** → **Add**.
2. Primera variable: tipo **Secret**, nombre `GITHUB_TOKEN`, valor: el token de la parte A, sin espacios.
3. Segunda variable: tipo **Text**, nombre `MODO`, valor `simulacion` (sin tilde y en minúsculas).
4. Pulsa **Deploy** (o **Save and deploy**).
5. Cierra la pestaña de GitHub con el token. Si lo pierdes, se genera otro.

## Parte D. Programar el reloj
1. En **Settings** → **Triggers** (o **Trigger events**) → **Cron Triggers** → **Add**.
2. Elige escribir una expresión propia (**Cron expression**) y pega: `5-55/10 * * * *`
3. Guarda. Significa "cada 10 minutos, a los :05, :15, :25…". Cloudflare trabaja en UTC, pero el código convierte a la hora de Chile y al cambio de hora.
4. En **Settings** → **Observability**, activa **Workers Logs** si está apagado.

## Parte E. Comprobar
El reloj solo llama a GitHub entre las **16:45 y las 02:55**, y a las 05:05, 05:25, 09:05, 09:35 y 12:05. A otras horas se activa y no hace nada: es normal. El cambio puede tardar unos 15 minutos en empezar.

1. Espera a uno de esos horarios.
2. Entra a https://github.com/andrxxsv122/betano-cuotas/actions
3. Deben aparecer ejecuciones llamadas **"Prop Lab · cloudflare · auto · simulación"**. No gastan créditos ni escriben datos.
4. En Cloudflare, la pestaña **Logs** (u **Observability**) debe decir `ok 204`.

| Si el registro dice | Qué pasó | Qué hacer |
|---|---|---|
| `HTTP 401` | Token mal copiado o vencido | Generar otro y reemplazar `GITHUB_TOKEN` |
| `HTTP 403` o `404` | Falta el permiso Actions o el repositorio | Editar el token en GitHub (pasos A6 y A7) |
| `HTTP 422` | GitHub no reconoció la orden | Avisar a Claude; no cambiar nada |
| Nada | Fuera de horario, o el cron no se guardó | Revisar la parte D |

## Parte F. Pasar a activo (después de 24 horas correctas)
1. **Settings** → **Variables and Secrets** → edita `MODO`.
2. Cambia `simulacion` por `activo` y pulsa **Deploy**.
3. Desde ahí las ejecuciones se llamarán "Prop Lab · cloudflare · auto", sin "simulación".

## Apagarlo
Borra el Cron Trigger de la parte D. El horario de GitHub y la guardia de cierres siguen funcionando.
Si crees que alguien vio el token: GitHub → **Fine-grained tokens** → `prop-lab-reloj` → **Delete** o **Revoke**, y genera otro.
