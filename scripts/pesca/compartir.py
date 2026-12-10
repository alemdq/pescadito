"""Páginas para compartir, con la vista previa del pronóstico.

Cuando alguien comparte un link en Telegram o WhatsApp, esas apps leen las etiquetas
og:title / og:description de la página para armar la tarjeta. Como la web es estática,
en cada corrida se genera una página chiquita por franja (web/c/AAAA-MM-DD-HH.html, que
habla del mejor spot) y una por franja y spot (web/c/AAAA-MM-DD-HH-spot.html, que habla
de ese spot); al abrirla, lleva a la web en ese día, franja y spot.
"""
import datetime as dt
import html

from . import config as C

CUANDO = ["de madrugada", "de madrugada", "temprano", "a la mañana", "al mediodía", "a la tarde", "al atardecer", "a la noche"]
DIRNOMBRE = {"N": "norte", "NE": "noreste", "E": "este", "SE": "sudeste", "S": "sur", "SO": "sudoeste", "O": "oeste", "NO": "noroeste"}
CORTES = {"lluvia": "lluvia", "prob": "probable lluvia", "ola": "olas grandes", "viento": "mucho viento"}


def nombre_archivo(fecha, desde, spot=None):
    return f"{fecha}-{desde:02d}{'-' + spot if spot else ''}.html"


def _clave(s):
    return -1 if s.get("n") is None else s["n"] * 100 + (s.get("raw") or 0)


def _detalle(franja, viento_kmh=None):
    extra = []
    if franja.get("marea"):
        extra.append(franja["marea"]["txt"])
    if franja.get("clima"):
        rumbo = DIRNOMBRE[franja["clima"]["rumbo"]]
        if viento_kmh is None:
            extra.append(f"viento del {rumbo} a {franja['clima']['kmh']} km/h")
        else:
            extra.append(f"viento del {rumbo}, en el spot {viento_kmh} km/h")
    return "; ".join(extra)


def textos(dia, franja, spots_por_id, categorias, spot=None):
    """(título, descripción) de la tarjeta para un día y una franja; con spot, de ese spot."""
    fecha = dt.date.fromisoformat(dia["fecha"])
    dia_txt = f"{dia['largo'].split(' ')[0].capitalize()} {fecha.day}"
    cuando = f"{dia_txt}, {CUANDO[franja['i']]} ({franja['desde']}–{franja['desde'] + 3} h)"
    orden = sorted([s for s in franja["spots"] if s.get("n") is not None], key=_clave, reverse=True)
    if not orden:
        return f"{cuando}: todavía sin pronóstico", "Pescadito: dónde y cuándo pescar en Mar del Plata."
    texto_cat = {c["clave"]: c["texto"] for c in categorias}
    mejor = orden[0]
    elegido = next((s for s in orden if s["id"] == spot), None)
    if elegido:
        return _textos_spot(cuando, elegido, mejor, franja, spots_por_id, texto_cat)
    if mejor["n"] == 0:
        motivos = sorted({CORTES[c["regla"]] for s in orden for c in s.get("cortes", [])})
        titulo = f"{cuando}: mejor quedarse en casa"
        desc = f"No conviene salir: {', '.join(motivos) or 'demasiado viento'}."
        return titulo, desc
    titulo = f"{cuando}: {texto_cat[mejor['cat']]} en {spots_por_id[mejor['id']]['nombre']} ({mejor['n']}/10)"
    partes = " · ".join(f"{spots_por_id[s['id']]['corto']} {s['n']}/10" for s in orden[:3])
    extra = _detalle(franja)
    desc = partes + (f". {extra[:1].upper()}{extra[1:]}." if extra else "")
    return titulo, desc


def _textos_spot(cuando, s, mejor, franja, spots_por_id, texto_cat):
    nombre = spots_por_id[s["id"]]["nombre"]
    if s["n"] == 0:
        motivos = sorted({CORTES[c["regla"]] for c in s.get("cortes", [])})
        titulo = f"{cuando}: en {nombre}, mejor quedarse en casa"
        desc = f"No conviene salir: {', '.join(motivos) or 'demasiado viento'}."
    else:
        titulo = f"{cuando}: {texto_cat[s['cat']]} en {nombre} ({s['n']}/10)"
        extra = _detalle(franja, s.get("eff"))
        desc = f"{extra[:1].upper()}{extra[1:]}." if extra else ""
    if mejor["id"] != s["id"] and mejor["n"] > s["n"]:
        desc += f" Lo mejor en esa franja: {spots_por_id[mejor['id']]['nombre']} ({mejor['n']}/10)."
    return titulo, desc.strip() or "Pescadito: dónde y cuándo pescar en Mar del Plata."


def pagina(datos, dia, franja, base, spot=None):
    spots = {s["id"]: s for s in datos["spots"]}
    titulo, desc = textos(dia, franja, spots, datos["categorias"], spot)
    nombre = nombre_archivo(dia["fecha"], franja["desde"], spot)
    destino = f"../?d={dia['fecha']}&f={franja['desde']}" + (f"&s={spot}" if spot else "")
    e = html.escape
    imagen = f"{base}icono-512.png" if base else "../icono-512.png"
    url = f"<meta property=\"og:url\" content=\"{e(base)}c/{nombre}\">\n" if base else ""
    # la página de franja respeta un ?s= viejo; la de spot ya lleva el spot en el destino
    leer_s = "null" if spot else "new URLSearchParams(location.search).get('s')"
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
var s = {leer_s};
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
    """{'AAAA-MM-DD-HH.html': html, 'AAAA-MM-DD-HH-spot.html': html} para todos los días, franjas y spots."""
    if base and not base.endswith("/"):
        base += "/"
    out = {}
    for d in datos["dias"]:
        for f in d["franjas"]:
            out[nombre_archivo(d["fecha"], f["desde"])] = pagina(datos, d, f, base)
            for s in datos["spots"]:
                out[nombre_archivo(d["fecha"], f["desde"], s["id"])] = pagina(datos, d, f, base, s["id"])
    return out
