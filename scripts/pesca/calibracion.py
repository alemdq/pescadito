"""Compara el puntaje con lo que contó la gente en "¿cómo te fue?".

Lee el resumen del registro compartido (GET /resumen) y arma, por categoría y por spot,
cuántas veces picó, picó poco o no picó nada.
"""
import logging

import requests

from . import puntaje as P

log = logging.getLogger(__name__)
MINIMO_PARA_AJUSTAR = 30


def traer(url):
    """Resumen del registro, o None si no está configurado o no responde."""
    if not url:
        return None
    try:
        r = requests.get(url.rstrip("/") + "/resumen", timeout=15)
        r.raise_for_status()
        return r.json()
    except Exception as e:  # noqa: BLE001
        log.warning("No se pudo leer el registro: %s", e)
        return None


def _vacio():
    return {"respuestas": 0, "pico": 0, "poco": 0, "nada": 0}


def resumir(resumen):
    """{'total', 'categorias': {clave: {...}}, 'spots': {id: {...}}}."""
    if not resumen:
        return None
    categorias, spots = {}, {}
    total = 0
    for f in resumen.get("filas", []):
        if f.get("n") is None or f.get("resp") not in ("pico", "poco", "nada"):
            continue
        cant = int(f.get("cant", 0))
        total += cant
        for grupo, clave in ((categorias, P.categoria(int(f["n"]))), (spots, f.get("spot"))):
            g = grupo.setdefault(clave, _vacio())
            g["respuestas"] += cant
            g[f["resp"]] += cant
    return {"total": total, "minimo": MINIMO_PARA_AJUSTAR, "categorias": categorias, "spots": spots}


def informe(cal):
    """Texto para leer en la terminal o en el registro de GitHub Actions."""
    if not cal or not cal["total"]:
        return "Todavía no hay respuestas en el registro."
    lineas = [f"Respuestas: {cal['total']} (para ajustar pesos conviene tener al menos {cal['minimo']})", ""]
    lineas.append(f"{'categoría':<16}{'resp.':>6}{'picó':>6}{'poco':>6}{'nada':>6}{'% picó':>8}")
    for clave in ("pinta", "zafa", "flojo", "casa"):
        g = cal["categorias"].get(clave)
        if g:
            lineas.append(f"{clave:<16}{g['respuestas']:>6}{g['pico']:>6}{g['poco']:>6}{g['nada']:>6}{100 * g['pico'] / g['respuestas']:>7.0f}%")
    lineas += ["", f"{'spot':<16}{'resp.':>6}{'picó':>6}{'poco':>6}{'nada':>6}"]
    for sid, g in sorted(cal["spots"].items()):
        lineas.append(f"{sid:<16}{g['respuestas']:>6}{g['pico']:>6}{g['poco']:>6}{g['nada']:>6}")
    tasa = {k: g["pico"] / g["respuestas"] for k, g in cal["categorias"].items() if g["respuestas"] >= 5}
    if "pinta" in tasa and "zafa" in tasa and tasa["pinta"] <= tasa["zafa"]:
        lineas += ["", "Ojo: con 'pinta bien' no picó más que con 'zafa'. Revisá los pesos en scripts/pesca/config.py."]
    if cal["total"] < cal["minimo"]:
        lineas += ["", f"Faltan {cal['minimo'] - cal['total']} respuestas para sacar conclusiones."]
    return "\n".join(lineas)
