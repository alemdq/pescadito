/* Pescadito — lee datos.json y dibuja la pantalla. Sin frameworks. */
'use strict';

const TZ = 'America/Argentina/Buenos_Aires';
const NOMBRE_FRANJA = ['madrugada', 'madrugada', 'amanecer', 'mañana', 'mediodía', 'tarde', 'atardecer', 'noche'];
const CUANDO_FRANJA = ['de madrugada', 'de madrugada', 'temprano', 'a la mañana', 'al mediodía', 'a la tarde', 'al atardecer', 'a la noche'];
const DIRNOMBRE = { N: 'norte', NE: 'noreste', E: 'este', SE: 'sudeste', S: 'sur', SO: 'sudoeste', O: 'oeste', NO: 'noroeste' };
const P = {
  sol: 'M12 8a4 4 0 1 0 0 8a4 4 0 1 0 0-8M12 2v2M12 20v2M2 12h2M20 12h2M4.9 4.9l1.4 1.4M17.7 17.7l1.4 1.4M4.9 19.1l1.4-1.4M17.7 6.3l1.4-1.4',
  luna: 'M20 14.5A8 8 0 1 1 9.5 4a6.5 6.5 0 0 0 10.5 10.5z',
  horizonte: 'M3 18h18M6 18a6 6 0 0 1 12 0M12 6v3M5.6 10.6l1.4 1.4M18.4 10.6l-1.4 1.4',
  marea: 'M2 10c2-2 4-2 6 0s4 2 6 0 4-2 6 0M2 16c2-2 4-2 6 0s4 2 6 0 4-2 6 0',
  viento: 'M3 8h10a3 3 0 1 0-3-3M3 12h15a3 3 0 1 1-3 3M3 16h8',
  agua: 'M12 3c3 4 6 7 6 11a6 6 0 0 1-12 0c0-4 3-7 6-11z',
  hora: 'M12 3a9 9 0 1 0 0 18a9 9 0 1 0 0-18M12 7v5l3 2',
  temporada: 'M4 6h16v14H4zM4 10h16M8 3v5M16 3v5',
  lluvia: 'M7 15a5 5 0 1 1 9.6-2H18a3 3 0 0 1 0 6H7a4 4 0 0 1 0-8M9 20l-1 2M13 20l-1 2',
  ola: 'M2 14c3-6 7-6 9-2 2 4 6 4 9-2M2 19c3-3 6-3 9 0s6 3 9 0',
  pez: 'M2 12c3-4 8-6 13-3l6-3v12l-6-3c-5 3-10 1-13-3zM7 11v.5',
  poco: 'M12 3a9 9 0 1 0 0 18a9 9 0 1 0 0-18M8 12h8',
  nada: 'M12 3a9 9 0 1 0 0 18a9 9 0 1 0 0-18M9 9l6 6M15 9l-6 6',
};
const ICONO_FRANJA = ['luna', 'luna', 'horizonte', 'sol', 'sol', 'sol', 'horizonte', 'luna'];

let D = null;
let AHORA = null;
let HOY = 0;          // índice del día de hoy en D.dias
let VIEJO = false;    // el archivo no trae el día de hoy
const E = { dia: 0, franja: null, spot: null };
const FEEDBACK = new Set(JSON.parse(localStorage.getItem('pesca-feedback-claves') || '[]'));

const $ = (id) => document.getElementById(id);
const esc = (s) => String(s ?? '').replace(/[&<>"']/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
const cap = (s) => (s ? s.charAt(0).toUpperCase() + s.slice(1) : '');
const coma = (n, d = 1) => Number(n).toFixed(d).replace('.', ',');
const ico = (k, extra = '') => `<svg viewBox="0 0 24 24" aria-hidden="true" ${extra}><path d="${P[k]}"/></svg>`;
const rango = (i) => `${D.franjas[i]}–${D.franjas[i] + 3} h`;

/* ─── Hora de Mar del Plata (o la que diga ?ahora=AAAA-MM-DDTHH:MM, para probar) ─── */
function ahoraBA() {
  const q = new URLSearchParams(location.search).get('ahora');
  if (q && /^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}$/.test(q)) {
    return { fecha: q.slice(0, 10), h: +q.slice(11, 13) + +q.slice(14, 16) / 60, hm: `${+q.slice(11, 13)}:${q.slice(14, 16)}`, prueba: true };
  }
  const partes = new Intl.DateTimeFormat('en-CA', {
    timeZone: TZ, year: 'numeric', month: '2-digit', day: '2-digit', hour: '2-digit', minute: '2-digit', hour12: false,
  }).formatToParts(new Date());
  const g = (k) => partes.find((x) => x.type === k).value;
  const hh = +g('hour') % 24;
  return { fecha: `${g('year')}-${g('month')}-${g('day')}`, h: hh + +g('minute') / 60, hm: `${hh}:${g('minute')}` };
}

/* ─── Puntajes ─── */
const clave = (s) => (s.n == null ? -1 : s.n * 100 + (s.raw || 0));
function cat(s) {
  if (!s || s.n == null) return { k: 'nada', t: 'sin datos' };
  const c = D.categorias.find((x) => s.n >= x.desde) || D.categorias[D.categorias.length - 1];
  return { k: c.clave, t: c.texto };
}
function topFranja(f) {
  return f.spots.reduce((m, s) => (m == null || clave(s) > clave(m) ? s : m), null);
}
function nombreSpot(id) { return D.spots.find((s) => s.id === id); }
function palabraViento(eff) {
  if (eff < 8) return 'casi sin viento';
  if (eff < 15) return 'brisa suave';
  if (eff <= D.cortes.viento_spot) return 'viento moderado';
  return 'demasiado viento';
}
function franjaAhora() { return E.dia === HOY && !VIEJO ? Math.min(7, Math.floor(AHORA.h / 3)) : null; }
function mejorDelDia(iDia) {
  const desde = iDia === HOY && !VIEJO ? Math.min(7, Math.floor(AHORA.h / 3)) : 0;
  let mejor = null;
  D.dias[iDia].franjas.forEach((f, fi) => {
    if (fi < desde) return;
    f.spots.forEach((s) => { if (!mejor || clave(s) > clave(mejor.s)) mejor = { s, fi, f }; });
  });
  return mejor;
}
function nombreDia(i) {
  if (i === HOY && !VIEJO) return 'hoy';
  if (i === HOY + 1 && !VIEJO) return 'mañana';
  return D.dias[i].corto;
}
function articuloDia(i) {
  const n = nombreDia(i);
  return n === 'hoy' || n === 'mañana' ? n : `el ${D.dias[i].largo.split(' ')[0]}`;
}

/* ─── Marea: curva entre pleamares y bajamares ─── */
function mareasDelDia(iDia) {
  const base = new Date(`${D.dias[iDia].fecha}T00:00:00-03:00`).getTime();
  return D.mareas.map((m) => ({ h: (new Date(m.t).getTime() - base) / 3.6e6, tipo: m.tipo, altura: m.altura ?? (m.tipo === 'alta' ? 1.3 : 0.7) }));
}
function alturaEn(ev, h) {
  for (let i = 0; i < ev.length - 1; i++) {
    const a = ev[i];
    const b = ev[i + 1];
    if (h >= a.h && h <= b.h) {
      const p = (h - a.h) / (b.h - a.h);
      return { alt: a.altura + (b.altura - a.altura) * (1 - Math.cos(Math.PI * p)) / 2, a, b };
    }
  }
  return null;
}
const hhmm = (h) => {
  let m = Math.round(h * 60);
  m = ((m % 1440) + 1440) % 1440;
  return `${Math.floor(m / 60)}:${String(m % 60).padStart(2, '0')}`;
};
const metros = (x) => `${coma(x, 1)} m`;
const lista = (xs) => (xs.length <= 1 ? xs.join('') : `${xs.slice(0, -1).join(', ')} y ${xs[xs.length - 1]}`);

/* ─── Dibujo ─── */
function render() {
  renderSaludo();
  renderDias();
  renderHero();
  renderFranjas();
  renderMarea();
  renderMapa();
  renderSpots();
  renderCuenta();
}

function renderSaludo() {
  // Saludo de pescador según cómo viene el día elegido (si es hoy, lo que queda)
  const mejor = mejorDelDia(E.dia);
  const tono = mejor && mejor.s && mejor.s.n != null ? cat(mejor.s).k : null;
  const dia = articuloDia(E.dia);
  const esHoy = dia === 'hoy';
  const saludo = {
    pinta: `¡${dia} pica!`,
    zafa: esHoy ? '¡que pique!' : `${dia} zafa`,
    flojo: `${dia}, flojito`,
    casa: esHoy ? 'mate en casa' : `${dia}, ni ahí`,
  }[tono] || '¡que pique!';
  $('saludo').textContent = saludo;
  $('saludo').style.fontSize = saludo.length <= 12 ? '52px' : saludo.length <= 16 ? '42px' : '34px';
  const d = D.dias[E.dia];
  $('fecha').textContent = E.dia === HOY && !VIEJO ? `${cap(d.largo)} · son las ${AHORA.hm}` : cap(d.largo);
  const avisos = [];
  if (AVISO_LINK) avisos.push(AVISO_LINK);
  if (D.demo) avisos.push('Datos de ejemplo para probar la web.');
  if (VIEJO) avisos.push('Mostramos el último pronóstico guardado: todavía no hay datos de hoy.');
  else {
    const horas = (Date.now() - new Date(D.generado).getTime()) / 3.6e6;
    if (!AHORA.prueba && horas > 3) avisos.push(`El pronóstico es de hace ${Math.round(horas)} horas.`);
  }
  const caidas = Object.entries(D.fuentes || {}).filter(([, v]) => v && v.ok === false).map(([k]) => k);
  if (caidas.length) avisos.push(`No respondió: ${lista(caidas)}. Usamos lo último guardado.`);
  $('aviso').hidden = !avisos.length;
  $('aviso').textContent = avisos.join(' ');
}

function renderDias() {
  const desde = VIEJO ? 0 : HOY;
  let html = '';
  for (let i = desde; i < D.dias.length; i++) {
    const m = mejorDelDia(i);
    const c = cat(m && m.s);
    html += `<button type="button" data-dia="${i}" aria-pressed="${i === E.dia}" aria-label="${esc(`${nombreDia(i)}, ${D.dias[i].largo}: ${c.t}`)}">
      <span>${esc(nombreDia(i))}</span><span class="barrita b-${c.k}"></span></button>`;
  }
  $('dias').innerHTML = html;
}

function renderHero() {
  const m = mejorDelDia(E.dia);
  const kicker = `¿dónde pesco ${articuloDia(E.dia)}?`;
  if (!m || m.s.n == null) {
    $('hero').className = 'hero c-nada';
    $('hero').innerHTML = `<div class="cuerpo"><h1>${esc(kicker)}</h1><div class="lugar">Sin datos todavía</div>
      <div class="linea">Todavía no llegó el pronóstico para este día.</div></div>`;
    return;
  }
  const c = cat(m.s);
  const spot = nombreSpot(m.s.id);
  const claro = c.k === 'flojo' || c.k === 'nada';
  const olaA = claro ? 'rgba(29,111,154,0.12)' : 'rgba(255,255,255,0.16)';
  const olaB = claro ? 'rgba(29,111,154,0.22)' : 'rgba(255,255,255,0.28)';
  let lugar = spot.nombre;
  let cuando = `${cap(CUANDO_FRANJA[m.fi])} (${rango(m.fi)}) · ${c.t}`;
  let linea = m.f.marea ? `${cap(m.f.marea.txt)} y ${palabraViento(m.s.eff)} en el spot (${m.s.eff} km/h).` : `${cap(palabraViento(m.s.eff))} en el spot (${m.s.eff} km/h).`;
  if (m.s.n === 0) {
    lugar = 'Mejor quedarse en casa';
    cuando = 'Ningún spot pinta bien';
    linea = textoCortes(m.s.cortes) || 'Demasiado viento en todos los spots.';
  }
  $('hero').className = `hero c-${c.k}`;
  $('hero').innerHTML = `<div class="cuerpo">
      <div class="fila"><h1>${esc(kicker)}</h1><div class="nota" aria-label="Puntaje ${m.s.n} de 10">${m.s.n}</div></div>
      <div class="lugar">${esc(lugar)}</div>
      <div class="cuando">${esc(cuando)}</div>
      <div class="linea">${esc(linea)}</div></div>
    <svg class="olas" viewBox="0 0 350 32" preserveAspectRatio="none" aria-hidden="true">
      <path d="M0 14 C30 4 60 4 90 14 S150 24 180 14 S240 4 270 14 S330 24 350 14 L350 32 L0 32 Z" fill="${olaA}"/>
      <path d="M0 22 C35 14 70 14 105 22 S175 30 210 22 S280 14 315 22 S345 28 350 24 L350 32 L0 32 Z" fill="${olaB}"/></svg>`;
}

function renderFranjas() {
  const dia = D.dias[E.dia];
  const ahora = franjaAhora();
  const sel = franjaSel();
  $('franjas').innerHTML = dia.franjas.map((f, i) => {
    const t = topFranja(f);
    const c = cat(t);
    const paso = ahora != null && i < ahora;
    const esAhora = ahora === i;
    const spot = t ? nombreSpot(t.id) : null;
    const aria = `${NOMBRE_FRANJA[i]}, ${rango(i)}${esAhora ? ', ahora' : ''}${paso ? ', ya pasó' : ''}: ${spot ? `mejor ${spot.nombre}, ${t.n}, ${c.t}` : 'sin datos'}`;
    return `<button type="button" data-franja="${i}" aria-pressed="${i === sel}" aria-label="${esc(aria)}" class="${paso ? 'c-paso' : `c-${c.k}`}">
      <span class="arriba">${ico(ICONO_FRANJA[i], 'width="20" height="20"')}<span class="num">${t && t.n != null ? t.n : '–'}</span></span>
      <span class="abajo"><b>${esAhora ? 'ahora' : NOMBRE_FRANJA[i]}</b><span>${rango(i)}</span></span></button>`;
  }).join('');
}

function franjaSel() {
  if (E.franja != null) return E.franja;
  const ahora = franjaAhora();
  if (ahora != null) return ahora;
  const m = mejorDelDia(E.dia);
  return m ? m.fi : 0;
}

function renderMarea() {
  const ev = mareasDelDia(E.dia);
  const W = 320;
  const y = (alt) => 10 + (1.6 - alt) * 45;
  let linea = '';
  for (let h = 0; h <= 24.001; h += 0.25) {
    const r = alturaEn(ev, h);
    if (!r) continue;
    linea += `${linea ? ' L' : 'M'}${(h / 24 * W).toFixed(1)} ${y(r.alt).toFixed(1)}`;
  }
  const sel = franjaSel();
  const marca = ((D.franjas[sel] + 1.5) / 24 * W).toFixed(1);

  // Pececitos: cuanto mejor la franja, más peces (hasta 6), debajo de la ola
  const dia = D.dias[E.dia];
  const ahora = franjaAhora();
  const tops = dia.franjas.map(topFranja);
  let peces = '';
  tops.forEach((t, i) => {
    if (!t || t.n == null) return;
    const cant = Math.max(0, Math.min(6, 2 * (t.n - 6)));
    const hc = D.franjas[i] + 1.5;
    const r = alturaEn(ev, hc);
    if (!r) return;
    const cx = hc / 24 * W;
    const cy = y(r.alt) + 10;
    for (let k = 0; k < cant; k++) {
      const fila = Math.floor(k / 3);
      const x = cx - 17 + (k % 3) * 11 + (fila % 2 ? 4 : 0);
      peces += `<span class="pez" style="left:${(x / W * 100).toFixed(2)}%;top:${(cy + fila * 12).toFixed(1)}px;opacity:${ahora != null && i < ahora ? 0.35 : 1}">
        <svg viewBox="0 0 24 24"><path d="M2 12c3-4 8-6 13-3l6-3v12l-6-3c-5 3-10 1-13-3z" fill="#1D6F9A"/><circle cx="7" cy="11" r="1.6" fill="#fff"/></svg></span>`;
    }
  });
  const maxN = Math.max(...tops.map((t) => (t && t.n != null ? t.n : -1)));
  const picantes = maxN >= 7 ? tops.map((t, i) => (t && t.n === maxN ? i : -1)).filter((i) => i >= 0) : [];
  const picTxt = picantes.length
    ? `Más pececitos, más pique. Lo más picante: ${lista(picantes.map((i) => rango(i) + (ahora != null && i < ahora ? ' (ya pasó)' : '')))}.`
    : sinPeces(dia, ahora);

  let frase = '';
  if (E.dia === HOY && !VIEJO) {
    const r = alturaEn(ev, AHORA.h);
    if (r) {
      frase = r.a.tipo === 'baja'
        ? `Ahora sube: pleamar a las ${hhmm(r.b.h)} (${metros(r.b.altura)}).`
        : `Ahora baja: bajamar a las ${hhmm(r.b.h)} (${metros(r.b.altura)}).`;
      const sig = ev.find((e) => e.h > r.b.h && e.h < 24);
      if (sig) frase += ` Después, ${sig.tipo === 'alta' ? 'pleamar' : 'bajamar'} a las ${hhmm(sig.h)}.`;
    }
  } else {
    const del = ev.filter((e) => e.h >= 0 && e.h < 24);
    const pl = del.filter((e) => e.tipo === 'alta').map((e) => hhmm(e.h));
    const ba = del.filter((e) => e.tipo === 'baja').map((e) => hhmm(e.h));
    frase = `Pleamar a las ${lista(pl)}; bajamar a las ${lista(ba)}.`;
  }
  if (!linea) frase = 'Todavía no hay datos de marea para este día.';

  $('marea').innerHTML = `<div class="titulo">la marea</div><p class="frase">${esc(frase)}</p>
    <div class="curva">
      <svg viewBox="0 0 ${W} 110" preserveAspectRatio="none" aria-hidden="true">
        ${linea ? `<path d="${linea} L${W} 110 L0 110 Z" fill="#d6eaf5" stroke="none"/><path d="${linea}" stroke="#1D6F9A" vector-effect="non-scaling-stroke"/>` : ''}
        <line x1="${marca}" x2="${marca}" y1="0" y2="110" stroke="#1d1d1d" stroke-dasharray="3 3" vector-effect="non-scaling-stroke"/>
      </svg>${peces}
    </div>
    <div class="ejes"><span>0</span><span>6</span><span>12</span><span>18</span><span>24 h</span></div>
    <p class="frase" style="font-size:13px">${esc(picTxt)}</p>`;
}

/* Por qué no hay pececitos y cuándo vuelve a picar */
function sinPeces(dia, ahora) {
  const quedan = dia.franjas.filter((f, i) => ahora == null || i >= ahora);
  const reglas = new Set();
  let olaMax = 0;
  quedan.forEach((f) => {
    f.spots.forEach((s) => s.cortes.forEach((c) => reglas.add(c.regla)));
    if (f.clima && f.clima.ola_max) olaMax = Math.max(olaMax, f.clima.ola_max);
  });
  const motivos = [];
  if (reglas.has('ola')) motivos.push(`olas de hasta ${coma(olaMax)} m`);
  if (reglas.has('lluvia') || reglas.has('prob')) motivos.push('lluvia');
  if (reglas.has('viento')) motivos.push('mucho viento');
  const esHoy = E.dia === HOY && !VIEJO;
  let txt = `${esHoy ? 'Hoy' : 'Este día'} no hay pececitos${motivos.length ? `: ${lista(motivos)}` : ''}.`;
  for (let j = E.dia + 1; j < D.dias.length; j++) {
    const m = mejorDelDia(j);
    if (m && m.s.n >= 7) {
      txt += ` ${cap(articuloDia(j))} ${CUANDO_FRANJA[m.fi]} vuelve a picar (${m.s.n}/10).`;
      break;
    }
  }
  return txt;
}

function encabezadoFranja() {
  const i = franjaSel();
  if (franjaAhora() === i) return `Ahora (${rango(i)})`;
  return `${cap(articuloDia(E.dia))} ${CUANDO_FRANJA[i]} (${rango(i)})`;
}

function spotSel() {
  if (E.spot) return E.spot;
  const t = topFranja(D.dias[E.dia].franjas[franjaSel()]);
  return t ? t.id : D.spots[0].id;
}

/* ─── Mapa: Leaflet con OpenStreetMap; si no carga, un plano simple ─── */
let MAPA = null;
const MARCAS = {};
function htmlPin(spot, s, sel, dy = 0) {
  const c = cat(s);
  const guia = dy ? `<span class="guia" style="height:${dy}px"></span><span class="punto"></span>` : '';
  return `${guia}<div class="pin${sel ? ' sel' : ''}" style="transform:translateY(${dy}px)"><span class="cuadro c-${c.k}">${s && s.n != null ? s.n : '–'}</span><span class="nombre">${esc(spot.corto)}</span></div>`;
}
/* Si dos spots quedan encimados en pantalla, baja el de más al sur y lo une con una línea a su lugar real */
function desplazamientos() {
  const pts = D.spots.map((sp) => ({ id: sp.id, p: MAPA.latLngToContainerPoint([sp.lat, sp.lon]) })).sort((a, b) => a.p.y - b.p.y);
  const puestos = [];
  const off = {};
  pts.forEach((x) => {
    let y = x.p.y;
    puestos.forEach((q) => { if (Math.abs(q.x - x.p.x) < 130 && y < q.y + 36) y = q.y + 36; });
    puestos.push({ x: x.p.x, y });
    off[x.id] = Math.round(y - x.p.y);
  });
  return off;
}
function renderMapa() {
  $('donde-sub').textContent = `${encabezadoFranja()} · tocá un spot`;
  const f = D.dias[E.dia].franjas[franjaSel()];
  const elegido = spotSel();
  if (window.L) {
    if (!MAPA) {
      MAPA = L.map('mapa', { zoomSnap: 0.25, scrollWheelZoom: false });
      L.tileLayer('https://tile.openstreetmap.org/{z}/{x}/{y}.png', {
        maxZoom: 18, attribution: '© colaboradores de <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a>',
      }).addTo(MAPA);
      MAPA.fitBounds(D.spots.map((s) => [s.lat, s.lon]), { paddingTopLeft: [40, 30], paddingBottomRight: [40, 90] });
      MAPA.on('zoomend', () => renderMapa());
      D.spots.forEach((sp) => {
        MARCAS[sp.id] = L.marker([sp.lat, sp.lon], { keyboard: true, riseOnHover: true })
          .on('click', () => elegir(sp.id)).addTo(MAPA);
      });
    }
    const off = desplazamientos();
    D.spots.forEach((sp) => {
      const s = f.spots.find((x) => x.id === sp.id);
      const sel = sp.id === elegido;
      MARCAS[sp.id].setIcon(L.divIcon({ className: 'pin-caja', html: htmlPin(sp, s, sel, off[sp.id]), iconSize: [30, 30], iconAnchor: [15, 15] }));
      MARCAS[sp.id].setZIndexOffset(sel ? 1000 : 0);
      const el = MARCAS[sp.id].getElement();
      if (el) {
        el.setAttribute('aria-label', `${sp.corto}: ${s && s.n != null ? s.n : 'sin datos'}, ${cat(s).t}`);
        el.setAttribute('role', 'button');
        el.setAttribute('aria-pressed', String(sel));
      }
    });
    return;
  }
  // Plano simple (sin internet o si el mapa no cargó)
  const lats = D.spots.map((s) => s.lat);
  const lons = D.spots.map((s) => s.lon);
  const [la0, la1, lo0, lo1] = [Math.min(...lats), Math.max(...lats), Math.min(...lons), Math.max(...lons)];
  const px = (s) => ({ x: 40 + ((s.lon - lo0) / (lo1 - lo0 || 1)) * 60, y: 6 + ((la1 - s.lat) / (la1 - la0 || 1)) * 88 });
  $('mapa').innerHTML = `<div class="mapa-plano">${D.spots.map((sp) => {
    const s = f.spots.find((x) => x.id === sp.id);
    const p = px(sp);
    return `<button type="button" data-spot="${sp.id}" aria-pressed="${sp.id === elegido}" aria-label="${esc(`${sp.corto}: ${s && s.n != null ? s.n : 'sin datos'}, ${cat(s).t}`)}"
      style="position:absolute;left:${p.x}%;top:${p.y}%;transform:translate(-100%,-50%);background:none;border:0;padding:0">${htmlPin(sp, s, sp.id === elegido)}</button>`;
  }).join('')}</div>`;
}

/* ─── Lista de spots ─── */
function textoCortes(cortes) {
  if (!cortes || !cortes.length) return '';
  const t = cortes.map((c) => ({
    lluvia: `lluvia de ${coma(c.valor)} mm`, prob: `${c.valor} % de probabilidad de lluvia`,
    ola: `olas de ${coma(c.valor)} m`, viento: `${c.valor} km/h de viento en el spot`,
  }[c.regla]));
  return `No conviene: ${lista(t)}.`;
}
function chip(v) {
  if (v >= 0.75) return '<span class="chip favor">a favor</span>';
  if (v >= 0.5) return '<span class="chip medio">más o menos</span>';
  return '<span class="chip contra">en contra</span>';
}
function razon(icono, texto, valor) {
  return `<div class="razon">${ico(icono)}<span class="texto">${esc(texto)}</span>${valor === 'contra' ? '<span class="chip contra">en contra</span>' : chip(valor)}</div>`;
}

function renderSpots() {
  const dia = D.dias[E.dia];
  const fi = franjaSel();
  const f = dia.franjas[fi];
  const elegido = spotSel();
  const enc = encabezadoFranja();
  $('spots-sub').textContent = `${enc}, de más a menos`;
  $('compartir-franja-txt').textContent = `Compartir ${enc.charAt(0).toLowerCase()}${enc.slice(1)}`;
  if (!f.spots.length) {
    $('spots').innerHTML = '<p class="sub">Todavía no hay pronóstico para esta franja.</p>';
    return;
  }
  const esAhora = franjaAhora() === fi;
  const ordenados = f.spots.slice().sort((a, b) => clave(b) - clave(a));
  $('spots').innerHTML = ordenados.map((s) => {
    const sp = nombreSpot(s.id);
    const c = cat(s);
    const abierto = s.id === elegido;
    const ancho = Math.max(3, (s.n || 0) * 10);
    let detalle = '';
    if (abierto) {
      const fbClave = `${dia.fecha}|${fi}|${s.id}`;
      const rep = Math.round((s.reparo || 0) * 100);
      const viento = f.clima ? `Viento del ${DIRNOMBRE[f.clima.rumbo]} a ${f.clima.kmh} km/h` : 'Sin datos de viento';
      const intro = s.cortes.length
        ? `${textoCortes(s.cortes)} ${viento}; acá te llegan ${s.eff}.`
        : `${viento}, pero este spot te tapa un ${rep}%.`;
      const razones = [
        f.marea ? razon('marea', cap(f.marea.txt), f.marea.v) : '',
        razon('viento', `${cap(palabraViento(s.eff))} (${s.eff} km/h)`, s.viento),
        f.agua ? razon('agua', cap(f.agua.txt), f.agua.v) : '',
        razon('hora', cap(f.hora.txt), f.hora.v),
        razon('temporada', 'Temporada', f.temporada.v),
        ...s.cortes.filter((k) => k.regla !== 'viento').map((k) => razon(k.regla === 'ola' ? 'ola' : 'lluvia',
          k.regla === 'ola' ? `Olas de ${coma(k.valor)} m` : k.regla === 'prob' ? `${k.valor} % de lluvia` : `Lluvia de ${coma(k.valor)} mm`, 'contra')),
      ].join('');
      let fb;
      if (esAhora && FEEDBACK.has(fbClave)) fb = `<div class="gracias">¡Gracias! Lo sumamos al historial de ${esc(sp.nombre)}.</div>`;
      else if (esAhora) {
        fb = `<div class="feedback"><div class="pregunta">¿cómo te fue?</div><div class="botones">
          <button type="button" data-fb="pico" data-clave="${esc(fbClave)}">${ico('pez')}picó</button>
          <button type="button" data-fb="poco" data-clave="${esc(fbClave)}">${ico('poco')}poco</button>
          <button type="button" data-fb="nada" data-clave="${esc(fbClave)}">${ico('nada')}nada</button></div></div>`;
      } else fb = '<p class="texto-chico">Cuando estés pescando, contanos cómo te fue desde la franja de ahora.</p>';
      detalle = `<div class="detalle">
        <p>${esc(intro)}</p>
        <div class="razones">${razones}</div>
        <div class="especies" aria-label="${esc(`Suele salir: ${lista(sp.especies)}`)}">${ico('pez')}${sp.especies.map((e) => `<span>${esc(e)}</span>`).join('')}</div>
        ${fb}
        <a href="#cuenta">Ver cómo sale el ${s.n}</a></div>`;
    }
    const bajo = s.cortes.length ? `${c.t} · ${textoCortes(s.cortes).replace('No conviene: ', '').replace(/\.$/, '')}` : `${c.t} · ${palabraViento(s.eff)} (${s.eff} km/h)`;
    return `<div class="spot" data-abierto="${abierto}">
      <button type="button" data-spot="${s.id}" aria-expanded="${abierto}">
        <span class="titulo"><span class="nombre">${esc(sp.nombre)}</span><span class="nota">${s.n ?? '–'}<small> / 10</small></span></span>
        <span class="barra-fondo" aria-hidden="true"><span class="b-${c.k}" style="width:${ancho}%"></span></span>
        <span class="bajo">${esc(bajo)}</span>
      </button>${detalle}</div>`;
  }).join('');
}

function textoCalibracion() {
  const cal = D.calibracion;
  if (!cal || !cal.total) return '';
  const partes = D.categorias.map((c) => {
    const g = cal.categorias[c.clave];
    return g && g.respuestas ? `con "${c.texto}" picó ${g.pico} de ${g.respuestas} veces` : '';
  }).filter(Boolean);
  const falta = cal.total < cal.minimo ? ` Todavía son pocas: con ${cal.minimo} ya se pueden ajustar los pesos.` : '';
  return `<p class="texto">Lo que nos contaron (${cal.total} ${cal.total === 1 ? 'respuesta' : 'respuestas'}): ${esc(lista(partes))}.${esc(falta)}</p>`;
}

function renderCuenta() {
  const p = D.pesos;
  const f = D.dias[E.dia].franjas[franjaSel()];
  const s = f.spots.find((x) => x.id === spotSel());
  let ejemplo = '';
  if (s && s.n != null) {
    const sp = nombreSpot(s.id);
    ejemplo = `Ejemplo, ${sp.nombre}: 10 × (${coma(p.marea, 2)}×${coma(f.marea ? f.marea.v : 0, 2)} + ${coma(p.viento, 2)}×${coma(s.viento, 2)} + ${coma(p.agua, 2)}×${coma(f.agua.v, 2)} + ${coma(p.hora, 2)}×${coma(f.hora.v, 2)} + ${coma(p.temporada, 2)}×${coma(f.temporada.v, 2)}) = ${coma(s.raw)}${s.cortes.length ? ', pero por los cortes queda en 0.' : ` → ${s.n}.`}`;
  }
  const k = D.cortes;
  const aprox = D.spots.filter((x) => x.coord_fuente !== 'publicada').map((x) => x.nombre);
  $('cuenta-cuerpo').innerHTML = `<div class="cuenta seccion">
    <p class="texto">Puntaje = 10 × (${coma(p.marea, 2)} marea + ${coma(p.viento, 2)} viento + ${coma(p.agua, 2)} agua + ${coma(p.hora, 2)} hora + ${coma(p.temporada, 2)} temporada), redondeado. Cada factor va de 0 a 1.</p>
    <p class="texto-chico">${esc(ejemplo)}</p>
    <div class="leyenda">
      <div class="c-pinta"><b>pinta bien</b><span>8 a 10</span></div>
      <div class="c-zafa"><b>zafa</b><span>6 a 7</span></div>
      <div class="c-flojo"><b>flojo</b><span>4 a 5</span></div>
      <div class="c-casa"><b>quedate en casa</b><span>0 a 3, o algún corte</span></div>
    </div>
    <p class="texto-chico">Queda en 0 si en alguna hora de la franja llueve más de ${k.lluvia_mm} mm, si la probabilidad de lluvia es de ${k.prob} % o más, si hay olas de ${coma(k.ola_m)} m o más, o si en el spot te llegan más de ${k.viento_spot} km/h de viento.</p>
    ${textoCalibracion()}
    <p class="texto-chico">Las reglas salen de notas de pesca de Mar del Plata y se van a ajustar con lo que nos cuenten en ¿cómo te fue?. ${aprox.length ? `Ubicación a confirmar en el lugar: ${esc(lista(aprox))}. ¿Estás en uno? <a href="ubicar.html">Marcá su ubicación con el GPS</a>.` : ''}</p>
  </div>`;
  const gen = new Date(D.generado);
  const cuando = isNaN(gen) ? '' : gen.toLocaleString('es-AR', { timeZone: TZ, day: 'numeric', month: 'short', hour: '2-digit', minute: '2-digit', hourCycle: 'h23' });
  $('pie').innerHTML = `<p>Actualizado: ${esc(cuando)} h.</p>
    <p>Clima y olas: <a href="https://open-meteo.com/">Open-Meteo</a> (CC BY 4.0). Mareas: tablademareas.com, solo como referencia para pesca deportiva; no sirven para navegar. Mapa: © colaboradores de OpenStreetMap.</p>`;
}

/* ─── Interacción ─── */
function anunciar(t) { $('anuncio').textContent = t; }
function elegir(id) {
  E.spot = id;
  render();
  const f = D.dias[E.dia].franjas[franjaSel()];
  const s = f.spots.find((x) => x.id === id);
  if (s) anunciar(`${nombreSpot(id).nombre}, ${encabezadoFranja()}: ${s.n}, ${cat(s).t}`);
}
function idCelu() {
  let id = localStorage.getItem('pesca-id');
  if (!id) {
    id = (crypto.randomUUID ? crypto.randomUUID() : `${Date.now()}-${Math.random()}`).replace(/[^a-z0-9-]/gi, '');
    localStorage.setItem('pesca-id', id);
  }
  return id;
}
function leerPendientes() { return JSON.parse(localStorage.getItem('pesca-feedback') || '[]'); }
async function enviarPendientes() {
  const url = (window.PESCA_FEEDBACK_URL || '').replace(/\/$/, '');
  if (!url || !navigator.onLine) return;
  const todos = leerPendientes();
  let cambio = false;
  for (const r of todos.filter((x) => !x.enviado)) {
    try {
      const resp = await fetch(`${url}/respuesta`, {
        method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ ...r, celu: idCelu() }),
      });
      // 2xx: guardado. 400: datos que el registro nunca va a aceptar (por ejemplo, de hace días): se descarta.
      // 403, 429 o 5xx: se reintenta la próxima vez.
      if (resp.ok || resp.status === 400) { r.enviado = true; cambio = true; }
    } catch (e) { break; } // sin conexión: se reintenta la próxima vez
  }
  if (cambio) localStorage.setItem('pesca-feedback', JSON.stringify(todos));
}
function guardarFeedback(claveFb, resp) {
  const [fecha, franja, spot] = claveFb.split('|');
  const f = D.dias.find((d) => d.fecha === fecha).franjas[+franja];
  const s = f.spots.find((x) => x.id === spot);
  const registro = { fecha, franja: D.franjas[+franja], spot, resp, n: s ? s.n : null, ts: new Date().toISOString() };
  const todos = leerPendientes();
  todos.push(registro);
  localStorage.setItem('pesca-feedback', JSON.stringify(todos.slice(-200)));
  FEEDBACK.add(claveFb);
  localStorage.setItem('pesca-feedback-claves', JSON.stringify([...FEEDBACK].slice(-200)));
  enviarPendientes();
}

function volverAlFoco(attr, valor) {
  const el = document.querySelector(`#${attr === 'spot' ? 'spots' : attr === 'dia' ? 'dias' : 'franjas'} [data-${attr}="${valor}"]`);
  if (el) el.focus({ preventScroll: true });
}

document.addEventListener('click', (ev) => {
  const b = ev.target.closest('button');
  if (!b || !D) return;
  if (b.dataset.dia != null) { E.dia = +b.dataset.dia; E.franja = null; render(); volverAlFoco('dia', b.dataset.dia); return; }
  if (b.dataset.franja != null) { E.franja = +b.dataset.franja; render(); volverAlFoco('franja', b.dataset.franja); return; }
  if (b.dataset.spot) { const id = b.dataset.spot; const enLista = !!b.closest('#spots'); elegir(id); if (enLista) volverAlFoco('spot', id); return; }
  if (b.dataset.fb) { guardarFeedback(b.dataset.clave, b.dataset.fb); render(); anunciar('¡Gracias! Lo guardamos.'); return; }
  if (b.id === 'compartir' || b.id === 'compartir-franja') { compartir(); return; }
  if (b.id === 'copiar-cerrar') { $('copiar').hidden = true; }
});

/* ─── Compartir: manda el link a la web en el día, la franja y el spot que se están mirando.
   El link apunta a una página (c/AAAA-MM-DD-HH.html, o c/AAAA-MM-DD-HH-spot.html si elegiste
   un spot) que arma la vista previa en Telegram o WhatsApp y después abre la web ahí. ─── */
function urlCompartir() {
  const fecha = D.dias[E.dia].fecha;
  const hh = String(D.franjas[franjaSel()]).padStart(2, '0');
  // Con un spot elegido, el link va a la página de ese spot, para que la vista previa hable de él
  return new URL(`c/${fecha}-${hh}${E.spot ? `-${E.spot}` : ''}.html`, location.href).toString();
}
let tToast = null;
function toast(texto) {
  const t = $('toast');
  t.textContent = texto;
  t.hidden = false;
  clearTimeout(tToast);
  tToast = setTimeout(() => { t.hidden = true; }, 3500);
}
async function compartir() {
  if (!D) return;
  const url = urlCompartir();
  if (navigator.share) {
    try { await navigator.share({ title: 'Pescadito', url }); return; } catch (e) { if (e && e.name === 'AbortError') return; }
  }
  try {
    await navigator.clipboard.writeText(url);
    toast('Link copiado. Pegalo en Telegram o WhatsApp.');
  } catch (e) {
    $('copiar-texto').value = url;
    $('copiar').hidden = false;
    $('copiar-texto').focus();
    $('copiar-texto').select();
  }
}

/* Si se abrió desde un link compartido (?d=AAAA-MM-DD&f=15&s=norte), mostrar ese pronóstico */
let AVISO_LINK = '';
function aplicarLink() {
  const q = new URLSearchParams(location.search);
  const qd = q.get('d');
  if (!qd) return false;
  const i = D.dias.findIndex((d) => d.fecha === qd);
  if (i < 0 || (!VIEJO && i < HOY)) {
    AVISO_LINK = 'El pronóstico que te pasaron ya pasó: te mostramos el de hoy.';
  } else {
    E.dia = i;
    const fi = D.franjas.indexOf(Number(q.get('f')));
    if (q.get('f') != null && fi >= 0) E.franja = fi;
    const s = q.get('s');
    if (s && D.spots.some((x) => x.id === s)) E.spot = s;
  }
  if (!q.has('ahora')) history.replaceState(null, '', location.pathname);
  return !AVISO_LINK;
}

async function iniciar() {
  AHORA = ahoraBA();
  try {
    const r = await fetch(`datos.json?t=${Date.now()}`, { cache: 'no-store' });
    D = await r.json();
  } catch (e) {
    $('hero').innerHTML = '<p class="cargando">No se pudo cargar el pronóstico. Probá de nuevo en un rato.</p>';
    return;
  }
  HOY = D.dias.findIndex((d) => d.fecha === AHORA.fecha);
  VIEJO = HOY < 0;
  if (VIEJO) HOY = D.dias.findIndex((d) => d.fecha > AHORA.fecha);
  if (HOY < 0) HOY = 0;
  E.dia = HOY;
  const porLink = aplicarLink();
  render();
  if (porLink) $('t-cuando').scrollIntoView({ block: 'start' });
}

window.addEventListener('online', enviarPendientes);
window.addEventListener('load', () => {
  iniciar();
  enviarPendientes();
  if ('serviceWorker' in navigator && !new URLSearchParams(location.search).has('ahora')) {
    navigator.serviceWorker.register('sw.js').catch(() => {});
  }
});
