"""Corre cada hora en GitHub Actions: junta los datos y escribe web/datos.json.

Uso: python scripts/actualizar.py
Nunca rompe por una fuente caída: usa lo último que se guardó y lo marca en el archivo.
"""
import datetime as dt
import json
import logging
import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from pesca import armar, calibracion, compartir, config as C, fuentes, mareas  # noqa: E402

RAIZ = Path(__file__).resolve().parents[1]
CACHE = RAIZ / "data" / "cache"
SALIDA = RAIZ / "web" / "datos.json"
COMPARTIR = RAIZ / "web" / "c"

logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")
log = logging.getLogger("actualizar")


def escribir_paginas(datos, base):
    """Páginas para compartir (web/c/): se borran las viejas y se escriben las de esta corrida."""
    COMPARTIR.mkdir(parents=True, exist_ok=True)
    for viejo in COMPARTIR.glob("*.html"):
        viejo.unlink()
    for nombre, html in compartir.paginas(datos, base).items():
        (COMPARTIR / nombre).write_text(html)


def main():
    CACHE.mkdir(parents=True, exist_ok=True)
    ahora = dt.datetime.now(C.TZ)
    hoy = ahora.date()

    clima_data, clima_ok = fuentes.clima(CACHE)
    olas_data, olas_ok = fuentes.olas(CACHE)
    mareas_dias, mareas_ok, mareas_obt = mareas.rango(
        hoy - dt.timedelta(days=1), hoy + dt.timedelta(days=C.DIAS + 1), hoy, CACHE)

    if not clima_data:
        log.error("No hay clima ni caché: sin viento no se puede puntuar. Se deja el archivo anterior.")
        return 0

    estado = {
        "clima": {"ok": clima_ok, "actualizado": clima_data.get("_obtenido")},
        "olas": {"ok": olas_ok, "actualizado": (olas_data or {}).get("_obtenido")},
        "mareas": {"ok": mareas_ok, "actualizado": mareas_obt},
    }
    datos = armar.armar(ahora, clima_data, olas_data, mareas_dias, estado)
    cal = calibracion.resumir(calibracion.traer(os.environ.get("REGISTRO_URL", "")))
    if cal:
        datos["calibracion"] = cal
        log.info("Calibración:\n%s", calibracion.informe(cal))
    SALIDA.write_text(json.dumps(datos, ensure_ascii=False, separators=(",", ":")))
    escribir_paginas(datos, os.environ.get("BASE_URL", ""))

    log.info("Fuentes: %s", json.dumps(estado, ensure_ascii=False))
    for d in datos["dias"]:
        mejor = max(((f["desde"], s["id"], s["n"]) for f in d["franjas"] for s in f["spots"] if s["n"] is not None),
                    key=lambda x: x[2], default=None)
        log.info("%s  mejor: %s", d["fecha"], f"{mejor[1]} {mejor[0]}–{mejor[0] + 3} h ({mejor[2]})" if mejor else "sin datos")
    return 0


if __name__ == "__main__":
    sys.exit(main())
