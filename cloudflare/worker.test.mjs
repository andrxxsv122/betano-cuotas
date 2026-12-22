import test from "node:test";
import assert from "node:assert/strict";
import w from "./worker.js";
const { horaChile, toca, llamar } = w._prueba;
const env = { GITHUB_TOKEN: "x", MODO: "activo" }, nada = async () => {};
test("hora de Chile en verano e invierno", () => {
  assert.equal(horaChile(new Date("2026-12-22T19:45:00Z")).minutos, 1005);
  assert.equal(horaChile(new Date("2027-06-22T20:45:00Z")).minutos, 1005);
});
test("llamadas por día: 67, con la diaria exacta y dos oportunidades por cierre", () => {
  const m = []; for (let i = 5; i < 1440; i += 10) if (toca(i)) m.push(i);
  assert.equal(m.length, 67); assert.ok(m.includes(1005));
  for (const ini of [1200, 1260, 1290, 1320, 1410, 1440, 1470])
    assert.ok(m.filter((x) => { const f = ini - (x < 180 && ini > 1400 ? x + 1440 : x); return f >= 10 && f <= 30; }).length >= 2, `${ini}`);
});
test("envía tarea auto; en simulación manda la hora y no otra cosa", async () => {
  let c; const ok = async (u, o) => { c = [u, JSON.parse(o.body), o.headers.Authorization]; return { ok: true, status: 204 }; };
  await llamar(env, new Date(), ok, nada);
  assert.deepEqual(c[1], { ref: "main", inputs: { tarea: "auto", reloj: "cloudflare" } }); assert.match(c[0], /betano-cuotas/);
  await llamar({ GITHUB_TOKEN: "x" }, new Date("2026-12-22T19:45:00Z"), ok, nada);
  assert.equal(c[1].inputs.simular_ahora, "2026-12-22T19:45:00.000Z");
});
test("reintenta errores temporales, no los de permiso, y no filtra el token", async () => {
  let n = 0; await llamar(env, new Date(), async () => ({ ok: ++n === 3, status: n === 3 ? 204 : 502 }), nada); assert.equal(n, 3);
  n = 0; await assert.rejects(llamar({ GITHUB_TOKEN: "secreto-xyz" }, new Date(), async () => { n++; return { ok: false, status: 403 }; }, nada),
    (e) => !e.message.includes("secreto-xyz")); assert.equal(n, 1);
});
test("fuera de horario no llama", async () => { await w.scheduled({ scheduledTime: Date.parse("2026-12-22T17:15:00Z") }, env, {}); });
