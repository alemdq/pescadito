"""Muestra cómo le va al puntaje según lo que contó la gente.

Uso: python scripts/calibrar.py https://pesca-mdp-registro.TU-USUARIO.workers.dev
(o con la variable de entorno REGISTRO_URL)
"""
import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from pesca import calibracion  # noqa: E402


def main():
    url = sys.argv[1] if len(sys.argv) > 1 else os.environ.get("REGISTRO_URL", "")
    if not url:
        print("Falta la dirección del registro (ver registro/README.md).")
        return 1
    resumen = calibracion.traer(url)
    if resumen is None:
        print("No se pudo leer el registro.")
        return 1
    print(calibracion.informe(calibracion.resumir(resumen)))
    return 0


if __name__ == "__main__":
    sys.exit(main())
