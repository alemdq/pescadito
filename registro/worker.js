/* Registro compartido de "¿cómo te fue?" — Cloudflare Worker + base D1.
 *
 * POST /respuesta  guarda una respuesta (la web la manda sola)
 * GET  /resumen    cuenta respuestas por spot, puntaje y respuesta (sin datos personales)
 */
const SPOTS = ['camet', 'iglesia', 'piedras', 'norte', 'sur', 'mogotes', 'faro'];
const FRANJAS = [0, 3, 6, 9, 12, 15, 18, 21];
const RESPUESTAS = ['pico', 'poco', 'nada'];
const MAX_POR_DIA = 20; // por celu, para frenar abusos

function origenes(env) {
  return (env.ORIGEN_PERMITIDO || '').split(',').map((s) => s.trim()).filter(Boolean);
}

function cabeceras(env, origen) {
  const lista = origenes(env);
  const permitido = lista.length === 0 ? '*' : lista.includes(origen) ? origen : lista[0];
  return {
    'Access-Control-Allow-Origin': permitido,
    'Access-Control-Allow-Methods': 'GET, POST, OPTIONS',
    'Access-Control-Allow-Headers': 'Content-Type',
    Vary: 'Origin',
  };
}

function json(datos, status, extra) {
  return new Response(JSON.stringify(datos), { status, headers: { 'Content-Type': 'application/json; charset=utf-8', ...extra } });
}

export function validar(b, ahora = new Date()) {
  if (!b || typeof b !== 'object') return 'cuerpo vacío';
  if (!/^\d{4}-\d{2}-\d{2}$/.test(b.fecha || '')) return 'fecha inválida';
  const dias = Math.abs((Date.parse(`${b.fecha}T12:00:00-03:00`) - ahora.getTime()) / 864e5);
  if (!(dias <= 2)) return 'fecha fuera de rango';
  if (!FRANJAS.includes(b.franja)) return 'franja inválida';
  if (!SPOTS.includes(b.spot)) return 'spot inválido';
  if (!RESPUESTAS.includes(b.resp)) return 'respuesta inválida';
  if (b.n !== null && b.n !== undefined && !(Number.isInteger(b.n) && b.n >= 0 && b.n <= 10)) return 'puntaje inválido';
  if (typeof b.celu !== 'string' || !/^[a-z0-9-]{8,64}$/i.test(b.celu)) return 'celu inválido';
  return null;
}

async function anonimo(texto, sal) {
  const bytes = await crypto.subtle.digest('SHA-256', new TextEncoder().encode(`${sal}:${texto}`));
  return [...new Uint8Array(bytes)].slice(0, 12).map((x) => x.toString(16).padStart(2, '0')).join('');
}

export default {
  async fetch(req, env) {
    const url = new URL(req.url);
    const origen = req.headers.get('Origin') || '';
    const h = cabeceras(env, origen);

    if (req.method === 'OPTIONS') return new Response(null, { status: 204, headers: h });

    if (req.method === 'POST' && url.pathname === '/respuesta') {
      const lista = origenes(env);
      if (lista.length && !lista.includes(origen)) return json({ error: 'origen no permitido' }, 403, h);
      let b;
      try { b = await req.json(); } catch { return json({ error: 'JSON inválido' }, 400, h); }
      const error = validar(b);
      if (error) return json({ error }, 400, h);

      const celu = await anonimo(b.celu, env.SAL || 'pesca-mdp');
      const ahora = new Date().toISOString();
      const fila = await env.DB.prepare('SELECT COUNT(*) AS c FROM respuestas WHERE celu = ? AND substr(creado, 1, 10) = ?')
        .bind(celu, ahora.slice(0, 10)).first();
      if (fila && fila.c >= MAX_POR_DIA) return json({ error: 'demasiadas respuestas hoy' }, 429, h);

      await env.DB.prepare(`INSERT INTO respuestas (fecha, franja, spot, resp, n, celu, creado) VALUES (?, ?, ?, ?, ?, ?, ?)
        ON CONFLICT (celu, fecha, franja, spot) DO UPDATE SET resp = excluded.resp, n = excluded.n, creado = excluded.creado`)
        .bind(b.fecha, b.franja, b.spot, b.resp, b.n ?? null, celu, ahora).run();
      return json({ ok: true }, 201, h);
    }

    if (req.method === 'GET' && url.pathname === '/resumen') {
      const { results } = await env.DB.prepare(
        'SELECT spot, n, resp, COUNT(*) AS cant FROM respuestas GROUP BY spot, n, resp ORDER BY spot, n, resp',
      ).all();
      const total = results.reduce((a, r) => a + r.cant, 0);
      return json({ total, filas: results }, 200, { ...h, 'Cache-Control': 'public, max-age=300' });
    }

    if (req.method === 'GET' && url.pathname === '/') return json({ ok: true, servicio: 'registro pesca-mdp' }, 200, h);
    return json({ error: 'no encontrado' }, 404, h);
  },
};
