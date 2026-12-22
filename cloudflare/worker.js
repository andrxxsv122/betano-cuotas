// Reloj de Prop Lab (22/12/2026). No tiene lógica del modelo: cada 10 min decide, según la hora de Chile, si llama a
// GitHub Actions. Qué hacer lo decide el despachador del repositorio, así que una llamada repetida no duplica nada.
// Secreto: GITHUB_TOKEN (token de grano fino, solo este repositorio, solo "Actions: Read and write").
// Variable: MODO = "simulacion" (no gasta ni escribe) o "activo".
const REPO = "andrxxsv122/betano-cuotas";
const FLUJO = "prop_lab_cierre_programado.yml";

function horaChile(fecha) {
  const p = Object.fromEntries(new Intl.DateTimeFormat("en-CA", {
    timeZone: "America/Santiago", hourCycle: "h23", year: "numeric", month: "2-digit", day: "2-digit", hour: "2-digit", minute: "2-digit",
  }).formatToParts(fecha).map((x) => [x.type, x.value]));
  return { minutos: Number(p.hour) * 60 + Number(p.minute), texto: `${p.year}-${p.month}-${p.day} ${p.hour}:${p.minute}` };
}

// 16:45-02:55 cada 10 min (diaria, reintentos, cierres, auditor) y llamadas sueltas de madrugada y mañana.
const SUELTAS = [305, 325, 545, 575, 725]; // 05:05, 05:25, 09:05, 09:35, 12:05
function toca(minutos) {
  return minutos >= 1005 || minutos < 180 || SUELTAS.some((s) => minutos >= s && minutos < s + 10);
}

async function llamar(env, ahora, pedir = fetch, pausa = (ms) => new Promise((r) => setTimeout(r, ms))) {
  const inputs = { tarea: "auto", reloj: "cloudflare" };
  if ((env.MODO || "simulacion") !== "activo") inputs.simular_ahora = ahora.toISOString();
  let ultimo = "";
  for (let i = 0; i < 3; i++) {
    try {
      const r = await pedir(`https://api.github.com/repos/${REPO}/actions/workflows/${FLUJO}/dispatches`, {
        method: "POST",
        headers: { Authorization: `Bearer ${env.GITHUB_TOKEN}`, Accept: "application/vnd.github+json", "User-Agent": "prop-lab-reloj", "X-GitHub-Api-Version": "2022-11-28" },
        body: JSON.stringify({ ref: "main", inputs }),
      });
      if (r.ok) return `ok ${r.status}`;
      ultimo = `HTTP ${r.status}`;
      if ([401, 403, 404, 422].includes(r.status)) break; // permiso o configuración: reintentar no sirve
    } catch (e) { ultimo = e.name; }
    await pausa(2000 * (i + 1));
  }
  throw new Error(`GitHub no aceptó la llamada: ${ultimo}`);
}

export default {
  _prueba: { horaChile, toca, llamar }, // solo para las pruebas; Cloudflare lo ignora
  async scheduled(evento, env, ctx) {
    const ahora = new Date(evento.scheduledTime);
    const h = horaChile(ahora);
    if (!toca(h.minutos)) return;
    console.log(`${h.texto} Chile · ${env.MODO || "simulacion"} · ${await llamar(env, ahora)}`);
  },
};
