"""Páginas para compartir: una por día y franja, con la vista previa del pronóstico.

Cuando alguien comparte un link en Telegram o WhatsApp, esas apps leen las etiquetas
og:title / og:description de la página para armar la tarjeta. Como la web es estática,
se genera una página chiquita por franja (web/c/AAAA-MM-DD-HH.html) en cada corrida;
al abrirla, lleva a la web en ese día y franja.
"""
import datetime as dt
import html

from . import config as C

CUANDO = ["de madrugada", "de madrugada", "temprano", "a la mañana", "al mediodía", "a la tarde", "al atardecer", "a la noche"]
DIRNOMBRE = {"N": "norte", "NE": "noreste", "E": "este", "SE": "sudeste", "S": "sur", "SO": "sudoeste", "O": "oeste", "NO": "noroeste"}
CORTES = {"lluvia": "lluvia", "prob": "probable lluvia", "ola": "olas grandes", "viento": "mucho viento"}


def nombre_archivo(fecha, desde):
    return f"{fecha}-{desde:02d}.html"


def _clave(s):
    return -1 if s.get("n") is None else s["n"] * 100 + (s.get("raw") or 0)


def textos(dia, franja, spots_por_id, categorias):
    """(título, descripción) de la tarjeta para un día y una franja."""
    fecha = dt.date.fromisoformat(dia["fecha"])
    dia_txt = f"{dia['largo'].split(' ')[0].capitalize()} {fecha.day}"
    cuando = f"{dia_txt}, {CUANDO[franja['i']]} ({franja['desde']}–{franja['desde'] + 3} h)"
    orden = sorted([s for s in franja["spots"] if s.get("n") is not None], key=_clave, reverse=True)
    if not orden:
        return f"{cuando}: todavía sin pronóstico", "Pescadito: dónde y cuándo pescar en Mar del Plata."
    texto_cat = {c["clave"]: c["texto"] for c in categorias}
    mejor = orden[0]
    if mejor["n"] == 0:
        motivos = sorted({CORTES[c["regla"]] for s in orden for c in s.get("cortes", [])})
        titulo = f"{cuando}: mejor quedarse en casa"
        desc = f"No conviene salir: {', '.join(motivos) or 'demasiado viento'}."
        return titulo, desc
    titulo = f"{cuando}: {texto_cat[mejor['cat']]} en {spots_por_id[mejor['id']]['nombre']} ({mejor['n']}/10)"
    partes = " · ".join(f"{spots_por_id[s['id']]['corto']} {s['n']}/10" for s in orden[:3])
    extra = []
    if franja.get("marea"):
        extra.append(franja["marea"]["txt"])
    if franja.get("clima"):
        extra.append(f"viento del {DIRNOMBRE[franja['clima']['rumbo']]} a {franja['clima']['kmh']} km/h")
    desc = partes + (f". {'; '.join(extra).capitalize()}." if extra else "")
    return titulo, desc


def pagina(datos, dia, franja, base):
    spots = {s["id"]: s for s in datos["spots"]}
    titulo, desc = textos(dia, franja, spots, datos["categorias"])
    nombre = nombre_archivo(dia["fecha"], franja["desde"])
    destino = f"../?d={dia['fecha']}&f={franja['desde']}"
    e = html.escape
    imagen = f"{base}icono-512.png" if base else "../icono-512.png"
    url = f"<meta property=\"og:url\" content=\"{e(base)}c/{nombre}\">\n" if base else ""
    return f"""<!doctype html>
<html lang="es">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{e(titulo)} · Pescadito</title>
<meta name="robots" content="noindex, nofollow">
<meta name="description" content="{e(desc)}">
<meta property="og:type" content="website">
<meta property="og:site_name" content="Pescadito">
<meta property="og:title" content="{e(titulo)}">
<meta property="og:description" content="{e(desc)}">
<meta property="og:image" content="{e(imagen)}">
{url}<meta property="og:locale" content="es_AR">
<meta name="twitter:card" content="summary">
<link rel="icon" type="image/png" href="../icono-192.png">
<script>
var s = new URLSearchParams(location.search).get('s');
location.replace('{destino}' + (s && /^[a-z]+$/.test(s) ? '&s=' + s : ''));
</script>
</head>
<body style="font-family:system-ui,sans-serif;padding:24px;background:#fbf8f2;color:#1d1d1d">
<p style="font-size:18px">{e(titulo)}</p>
<p>{e(desc)}</p>
<p><a href="{e(destino)}">Ver el pronóstico en Pescadito</a></p>
</body>
</html>
"""


def paginas(datos, base=""):
    """{'AAAA-MM-DD-HH.html': html} para todos los días y franjas."""
    if base and not base.endswith("/"):
        base += "/"
    return {nombre_archivo(d["fecha"], f["desde"]): pagina(datos, d, f, base) for d in datos["dias"] for f in d["franjas"]}
