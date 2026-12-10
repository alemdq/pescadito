"""Pruebas sin internet: lector de mareas, factores, cortes, puntaje y armado del archivo."""
import datetime as dt
import json
import sys
import unittest
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ / "scripts"))
sys.path.insert(0, str(Path(__file__).parent))

from pesca import armar, calibracion, compartir, config as C, mareas, puntaje as P  # noqa: E402
from pesca.spots import SPOTS, validar  # noqa: E402
import sinteticos as S  # noqa: E402

FIX = Path(__file__).parent / "fixtures"


def _t(fecha, h, m=0):
    return dt.datetime(fecha.year, fecha.month, fecha.day, h, m, tzinfo=C.TZ)


class Spots(unittest.TestCase):
    def test_validos(self):
        self.assertTrue(validar())
        self.assertEqual(len(SPOTS), 7)


class Mareas(unittest.TestCase):
    def test_muestra_real(self):
        dias = mareas.leer_tabla((FIX / "mareas_muestra.html").read_text())
        esperadas = json.loads((FIX / "mareas_esperadas.json").read_text())
        self.assertEqual(sorted(dias), ["2026-10-10", "2026-10-11", "2026-10-31"])
        for fecha, d in dias.items():
            self.assertEqual(d["mareas"], esperadas[fecha]["mareas"], fecha)
        self.assertEqual(dias["2026-10-10"]["sol"], {"sale": "06:09", "pone": "19:04"})

    def test_eventos_ordenados(self):
        ev = mareas.eventos(S.mareas_dias(), dt.date(2026, 10, 9), dt.date(2026, 10, 12))
        self.assertGreater(len(ev), 10)
        self.assertEqual(ev, sorted(ev, key=lambda e: e["dt"]))


class Factores(unittest.TestCase):
    def setUp(self):
        self.ev = mareas.eventos(S.mareas_dias(), dt.date(2026, 10, 8), dt.date(2026, 10, 11))

    def test_marea_subiendo_mejora(self):
        bajas = [e for e in self.ev if e["tipo"] == "baja"]
        b = bajas[1]
        sig = next(e for e in self.ev if e["dt"] > b["dt"])
        mitad = b["dt"] + (sig["dt"] - b["dt"]) / 2
        cerca = sig["dt"] - dt.timedelta(minutes=10)
        m1, m2 = P.marea(mitad, self.ev), P.marea(cerca, self.ev)
        self.assertTrue(m1["sube"])
        self.assertLess(m1["v"], m2["v"])

    def test_despues_de_pleamar(self):
        alta = next(e for e in self.ev if e["tipo"] == "alta")
        self.assertEqual(P.marea(alta["dt"] + dt.timedelta(hours=1), self.ev)["v"], 1.0)
        self.assertEqual(P.marea(alta["dt"] + dt.timedelta(hours=2.5), self.ev)["v"], 0.7)

    def test_sin_mareas(self):
        self.assertIsNone(P.marea(_t(dt.date(2030, 1, 1), 10), self.ev))

    def test_hora(self):
        sol = {"sale": "06:40", "pone": "19:30"}
        d = dt.date(2026, 10, 9)
        self.assertEqual(P.hora(_t(d, 23), sol)["v"], 1.0)
        self.assertEqual(P.hora(_t(d, 7), sol)["v"], 0.8)
        self.assertEqual(P.hora(_t(d, 13), sol)["v"], 0.45)
        self.assertEqual(P.hora(_t(d, 19, 45), sol)["v"], 0.8)

    def test_rumbo(self):
        self.assertEqual(P.rumbo(0), "N")
        self.assertEqual(P.rumbo(181), "S")
        self.assertEqual(P.rumbo(350), "N")
        self.assertEqual(P.rumbo(225), "SO")

    def test_viento_en_spot(self):
        norte = next(s for s in SPOTS if s["id"] == "norte")
        self.assertEqual(P.viento_en_spot(20, "S", norte), 4)   # tapa 80 %
        self.assertEqual(P.viento_en_spot(20, "N", norte), 18)  # tapa 10 %


class Puntaje(unittest.TestCase):
    comunes = {"marea": {"v": 1.0, "txt": ""}, "hora": {"v": 1.0, "txt": ""},
               "agua": {"v": 0.9, "txt": ""}, "temporada": {"v": 0.95, "txt": ""}}

    def test_rango_y_redondeo(self):
        for s in SPOTS:
            for rumbo in P.RUMBOS:
                for kmh in (0, 10, 20, 30, 45):
                    r = P.puntuar(s, {"kmh": kmh, "rumbo": rumbo}, self.comunes)
                    self.assertTrue(0 <= r["n"] <= 10, r)
                    self.assertIn(r["cat"], {"pinta", "zafa", "flojo", "casa"})

    def test_cortes(self):
        s = SPOTS[3]
        for extra, regla in (({"lluvia_max": 5}, "lluvia"), ({"prob_max": 80}, "prob"), ({"ola_max": 1.7}, "ola")):
            r = P.puntuar(s, {"kmh": 5, "rumbo": "S", **extra}, self.comunes)
            self.assertEqual(r["n"], 0)
            self.assertEqual(r["cat"], "casa")
            self.assertEqual(r["cortes"][0]["regla"], regla)
        r = P.puntuar(s, {"kmh": 40, "rumbo": "N"}, self.comunes)
        self.assertEqual(r["cortes"][-1]["regla"], "viento")

    def test_reparo_cambia_el_orden(self):
        norte = next(s for s in SPOTS if s["id"] == "norte")
        sur = next(s for s in SPOTS if s["id"] == "sur")
        con_sur = {"kmh": 18, "rumbo": "S"}
        con_norte = {"kmh": 18, "rumbo": "N"}
        self.assertGreater(P.puntuar(norte, con_sur, self.comunes)["n"], P.puntuar(sur, con_sur, self.comunes)["n"])
        self.assertGreater(P.puntuar(sur, con_norte, self.comunes)["n"], P.puntuar(norte, con_norte, self.comunes)["n"])

    def test_redondeo_comercial(self):
        self.assertEqual(P.redondear(8.5), 9)
        self.assertEqual(P.redondear(7.49), 7)


class Armado(unittest.TestCase):
    def test_sin_internet(self):
        ahora = _t(S.INICIO, 11, 14)
        estado = {"clima": {"ok": True}, "olas": {"ok": True}, "mareas": {"ok": True}}
        datos = armar.armar(ahora, S.clima(), S.olas(), S.mareas_dias(), estado)
        json.dumps(datos, ensure_ascii=False)
        self.assertEqual(len(datos["dias"]), C.DIAS)
        self.assertEqual(datos["dias"][0]["fecha"], "2026-10-09")
        for d in datos["dias"]:
            self.assertEqual(len(d["franjas"]), 8)
            for f in d["franjas"]:
                self.assertEqual(len(f["spots"]), 7)
                for s in f["spots"]:
                    self.assertTrue(0 <= s["n"] <= 10)
        # día 3 (11/10): llueve a la tarde → franja 15–18 en 0 para todos
        tarde = datos["dias"][2]["franjas"][5]
        self.assertTrue(all(s["n"] == 0 and s["cortes"] for s in tarde["spots"]))
        # día 5 (13/10): olas de 1,8 m → todo en 0
        self.assertTrue(all(s["n"] == 0 for f in datos["dias"][4]["franjas"] for s in f["spots"]))
        tiempos = [m["t"] for m in datos["mareas"]]
        self.assertEqual(tiempos, sorted(tiempos))


class Compartir(unittest.TestCase):
    def test_paginas(self):
        ahora = _t(S.INICIO, 11, 14)
        datos = armar.armar(ahora, S.clima(), S.olas(), S.mareas_dias(), {})
        pags = compartir.paginas(datos, "https://alemdq.github.io/pescadito")
        self.assertEqual(len(pags), C.DIAS * len(C.FRANJAS) * (1 + len(datos["spots"])))
        p = pags["2026-10-10-15.html"]
        self.assertIn('<meta property="og:title" content="Sábado 10, a la tarde (15–18 h): ', p)
        self.assertIn('content="https://alemdq.github.io/pescadito/c/2026-10-10-15.html"', p)
        self.assertIn("location.replace('../?d=2026-10-10&f=15'", p)
        # día con olas grandes: la tarjeta dice que no conviene
        self.assertIn("mejor quedarse en casa", pags["2026-10-13-09.html"])
        self.assertIn("olas grandes", pags["2026-10-13-09.html"])
        # con un spot elegido, la tarjeta habla de ese spot y la web abre en él
        franja = next(f for f in datos["dias"][1]["franjas"] if f["desde"] == 15)
        orden = sorted(franja["spots"], key=lambda s: (s["n"], s["raw"]), reverse=True)
        mejor, otro = orden[0], orden[-1]
        nombres = {s["id"]: s["nombre"] for s in datos["spots"]}
        p = pags[f"2026-10-10-15-{otro['id']}.html"]
        self.assertIn(f"en {nombres[otro['id']]}", p.split('og:title" content="')[1].split('"')[0])
        self.assertIn(f"location.replace('../?d=2026-10-10&f=15&s={otro['id']}'", p)
        if mejor["n"] > otro["n"]:
            self.assertIn(f"Lo mejor en esa franja: {nombres[mejor['id']]}", p)


class Calibracion(unittest.TestCase):
    def test_resumen(self):
        resumen = {"total": 6, "filas": [
            {"spot": "norte", "n": 9, "resp": "pico", "cant": 3},
            {"spot": "norte", "n": 8, "resp": "nada", "cant": 1},
            {"spot": "sur", "n": 6, "resp": "poco", "cant": 2},
            {"spot": "sur", "n": None, "resp": "pico", "cant": 4},
        ]}
        cal = calibracion.resumir(resumen)
        self.assertEqual(cal["total"], 6)
        self.assertEqual(cal["categorias"]["pinta"], {"respuestas": 4, "pico": 3, "poco": 0, "nada": 1})
        self.assertEqual(cal["spots"]["sur"]["poco"], 2)
        texto = calibracion.informe(cal)
        self.assertIn("Faltan 24 respuestas", texto)

    def test_sin_registro(self):
        self.assertIsNone(calibracion.traer(""))
        self.assertIsNone(calibracion.resumir(None))


if __name__ == "__main__":
    unittest.main()
