"""Arma web/datos.json con datos de ejemplo, para ver la web sin internet.

Uso:
  python tests/demo.py
  python -m http.server -d web 8000
  abrir http://localhost:8000/?ahora=2026-10-09T11:14
(el parámetro ?ahora= hace que la web se comporte como si fuera esa fecha y hora)
"""
import datetime as dt
import json
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ / "scripts"))
sys.path.insert(0, str(Path(__file__).parent))

from pesca import armar, compartir, config as C  # noqa: E402
import sinteticos as S  # noqa: E402


def main():
    ahora = dt.datetime(S.INICIO.year, S.INICIO.month, S.INICIO.day, 11, 14, tzinfo=C.TZ)
    estado = {
        "clima": {"ok": True, "actualizado": "2026-10-09T11:07"},
        "olas": {"ok": True, "actualizado": "2026-10-09T11:07"},
        "mareas": {"ok": True, "actualizado": "2026-10-09"},
    }
    datos = armar.armar(ahora, S.clima(), S.olas(), S.mareas_dias(), estado)
    datos["demo"] = True
    salida = RAIZ / "web" / "datos.json"
    salida.write_text(json.dumps(datos, ensure_ascii=False, separators=(",", ":")))
    print(f"Escrito {salida} ({salida.stat().st_size // 1024} KB)")
    carpeta = RAIZ / "web" / "c"
    carpeta.mkdir(exist_ok=True)
    for viejo in carpeta.glob("*.html"):
        viejo.unlink()
    for nombre, html in compartir.paginas(datos).items():
        (carpeta / nombre).write_text(html)
    for d in datos["dias"]:
        fila = " ".join(f"{max((s['n'] for s in f['spots']), default='-'):>2}" for f in d["franjas"])
        print(d["fecha"], fila)


if __name__ == "__main__":
    main()
