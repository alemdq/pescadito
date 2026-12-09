// Prueba del Worker sin Cloudflare: usa SQLite de Node con el mismo schema.sql.
// Uso: node registro/prueba.mjs
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { DatabaseSync } from 'node:sqlite';
import worker, { validar } from './worker.js';

const sqlite = new DatabaseSync(':memory:');
sqlite.exec(readFileSync(new URL('./schema.sql', import.meta.url), 'utf8'));

// Imita la API de D1: prepare().bind().first()/all()/run()
const DB = {
  prepare(sql) {
    const st = sqlite.prepare(sql);
    let args = [];
    return {
      bind(...a) { args = a; return this; },
      async first() { return st.get(...args); },
      async all() { return { results: st.all(...args) }; },
      async run() { return st.run(...args); },
    };
  },
};
const env = { DB, ORIGEN_PERMITIDO: 'https://alemdq.github.io', SAL: 'prueba' };
const ORIGEN = 'https://alemdq.github.io';
const hoy = new Date(Date.now() - 3 * 3600e3).toISOString().slice(0, 10);
const base = { fecha: hoy, franja: 18, spot: 'norte', resp: 'pico', n: 8, celu: 'abc12345-uno' };

const pedir = (metodo, ruta, cuerpo, origen = ORIGEN) => worker.fetch(new Request(`https://registro.test${ruta}`, {
  method: metodo, headers: { Origin: origen, 'Content-Type': 'application/json' }, body: cuerpo ? JSON.stringify(cuerpo) : undefined,
}), env);

// Validación
assert.equal(validar(base), null);
assert.equal(validar({ ...base, spot: 'otro' }), 'spot inválido');
assert.equal(validar({ ...base, franja: 4 }), 'franja inválida');
assert.equal(validar({ ...base, resp: 'mucho' }), 'respuesta inválida');
assert.equal(validar({ ...base, fecha: '2020-01-01' }), 'fecha fuera de rango');
assert.equal(validar({ ...base, n: 11 }), 'puntaje inválido');
assert.equal(validar({ ...base, celu: 'x' }), 'celu inválido');

// Guardar, actualizar la misma respuesta y contar
let r = await pedir('POST', '/respuesta', base);
assert.equal(r.status, 201);
assert.equal(r.headers.get('Access-Control-Allow-Origin'), ORIGEN);
r = await pedir('POST', '/respuesta', { ...base, resp: 'poco' });
assert.equal(r.status, 201);
r = await pedir('POST', '/respuesta', { ...base, celu: 'zzz98765-dos', resp: 'nada', n: 3 });
assert.equal(r.status, 201);
r = await pedir('GET', '/resumen');
const resumen = await r.json();
assert.equal(resumen.total, 2, 'la misma persona en el mismo spot y franja cuenta una vez');
assert.deepEqual(resumen.filas.map((f) => `${f.spot}:${f.n}:${f.resp}:${f.cant}`).sort(), ['norte:3:nada:1', 'norte:8:poco:1']);

// Errores
assert.equal((await pedir('POST', '/respuesta', { ...base, spot: 'otro' })).status, 400);
assert.equal((await pedir('POST', '/respuesta', base, 'https://otro.sitio')).status, 403);
assert.equal((await pedir('GET', '/nada')).status, 404);
assert.equal((await pedir('OPTIONS', '/respuesta')).status, 204);

// Límite diario por celu
let ultimo;
for (let i = 0; i < 25; i++) {
  ultimo = await pedir('POST', '/respuesta', { ...base, celu: 'limite-0001', franja: [0, 3, 6, 9, 12, 15, 18, 21][i % 8], spot: ['camet', 'iglesia', 'piedras', 'norte', 'sur', 'mogotes', 'faro'][i % 7] });
}
assert.equal(ultimo.status, 429);

// No se guarda el código del celu tal cual
const crudo = sqlite.prepare("SELECT COUNT(*) AS c FROM respuestas WHERE celu = 'abc12345-uno'").get();
assert.equal(crudo.c, 0);

console.log('registro: todas las pruebas pasaron');
