"""Puntaje de 0 a 10 por spot y franja.

Puntaje = 10 × (0,30 marea + 0,25 viento + 0,15 agua + 0,15 hora + 0,15 temporada)
Cada factor va de 0 a 1. Si pasa algún corte (lluvia, olas o demasiado viento en el
spot), el puntaje es 0.
"""
import datetime as dt
import math

from . import config as C

RUMBOS = ["N", "NE", "E", "SE", "S", "SO", "O", "NO"]


def rumbo(grados):
    """Grados → rumbo de 8 puntos (igual que el bot)."""
    if grados is None:
        return None
    return RUMBOS[round(grados / 45) % 8]


def redondear(x):
    """Redondeo comercial (8,5 → 9), no el de Python (8,5 → 8)."""
    return int(math.floor(x + 0.5))


# ─── Factores ───

def marea(t, eventos):
    """Factor de marea en el momento t.

    Sube desde la bajamar hasta la pleamar (mejor cuanto más cerca), lo mejor es
    hasta 1,5 h después de la pleamar, después empieza la bajante.
    `eventos`: lista ordenada de {'dt', 'tipo': 'alta'|'baja', 'altura'}.
    """
    for a, b in zip(eventos, eventos[1:]):
        if a["dt"] <= t <= b["dt"]:
            total = (b["dt"] - a["dt"]).total_seconds()
            pasado = (t - a["dt"]).total_seconds()
            p = pasado / total if total else 0
            if a["tipo"] == "baja":
                if p < 0.12:
                    return {"v": 0.5, "txt": "marea parada en bajamar", "sube": True}
                return {"v": round(0.6 + 0.4 * p, 2), "txt": "marea subiendo", "sube": True}
            horas = pasado / 3600
            if horas <= 1.5:
                return {"v": 1.0, "txt": "recién pasada la pleamar", "sube": False}
            if horas <= 3:
                return {"v": 0.7, "txt": "empieza la bajante", "sube": False}
            return {"v": 0.35, "txt": "marea bajando", "sube": False}
    return None


def _min(hhmm):
    h, m = map(int, hhmm.split(":"))
    return h * 60 + m


def hora(t, sol=None):
    """Factor de hora: noche lo mejor, amanecer/atardecer bien, de día menos."""
    sale = _min(sol["sale"]) if sol and sol.get("sale") else 6 * 60
    pone = _min(sol["pone"]) if sol and sol.get("pone") else 20 * 60
    m = t.hour * 60 + t.minute
    if abs(m - sale) <= 90:
        return {"v": 0.8, "txt": "amanecer, buen momento"}
    if abs(m - pone) <= 90:
        return {"v": 0.8, "txt": "atardecer, buen momento"}
    if sale < m < pone:
        return {"v": 0.45, "txt": "de día rinde menos"}
    return {"v": 1.0, "txt": "noche, el mejor momento"}


def agua(rumbo_viento):
    v = C.AGUA_POR_RUMBO.get(rumbo_viento)
    if v is None:
        return None
    return {"v": v, "txt": "agua clara por el viento" if v >= 0.75 else "agua turbia por el viento"}


def temporada(mes):
    return {"v": C.TEMPORADA_POR_MES[mes], "txt": "temporada"}


def viento_en_spot(kmh, rumbo_viento, spot):
    """Viento que llega al spot después del reparo."""
    if kmh is None or rumbo_viento is None:
        return None
    return redondear(kmh * (1 - spot["reparo"][rumbo_viento]))


def viento(eff):
    return round(max(0.0, 1 - eff / C.VIENTO_FACTOR_CERO), 2)


def palabra_viento(eff):
    if eff < 8:
        return "casi sin viento"
    if eff < 15:
        return "brisa suave"
    if eff <= C.CORTE_VIENTO_SPOT:
        return "viento moderado"
    return "demasiado viento"


# ─── Cortes y categoría ───

def cortes(clima, eff):
    """Lista de cortes que pasan. Vacía = se puede pescar."""
    out = []
    if (clima.get("lluvia_max") or 0) > C.CORTE_LLUVIA_MM:
        out.append({"regla": "lluvia", "valor": clima["lluvia_max"], "limite": C.CORTE_LLUVIA_MM})
    if (clima.get("prob_max") or 0) >= C.CORTE_PROB_LLUVIA:
        out.append({"regla": "prob", "valor": clima["prob_max"], "limite": C.CORTE_PROB_LLUVIA})
    if clima.get("ola_max") is not None and clima["ola_max"] >= C.CORTE_OLA_M:
        out.append({"regla": "ola", "valor": clima["ola_max"], "limite": C.CORTE_OLA_M})
    if eff is not None and eff > C.CORTE_VIENTO_SPOT:
        out.append({"regla": "viento", "valor": eff, "limite": C.CORTE_VIENTO_SPOT})
    return out


def categoria(n):
    for desde, clave, _ in C.CATEGORIAS:
        if n >= desde:
            return clave
    return C.CATEGORIAS[-1][1]


def puntuar(spot, clima, comunes):
    """Puntaje de un spot en una franja.

    `clima`: resumen de la franja (kmh, rumbo, lluvia_max, prob_max, ola_max).
    `comunes`: factores iguales para todos los spots {'marea', 'hora', 'agua', 'temporada'}.
    """
    eff = viento_en_spot(clima.get("kmh"), clima.get("rumbo"), spot)
    if eff is None or comunes["marea"] is None or comunes["agua"] is None:
        return {"id": spot["id"], "n": None, "cat": None, "eff": eff, "cortes": []}
    v = viento(eff)
    raw = 10 * (C.PESO_MAREA * comunes["marea"]["v"] + C.PESO_VIENTO * v
                + C.PESO_AGUA * comunes["agua"]["v"] + C.PESO_HORA * comunes["hora"]["v"]
                + C.PESO_TEMPORADA * comunes["temporada"]["v"])
    c = cortes(clima, eff)
    n = 0 if c else redondear(raw)
    return {
        "id": spot["id"],
        "n": n,
        "raw": round(raw, 2),
        "cat": categoria(n),
        "eff": eff,
        "reparo": spot["reparo"][clima["rumbo"]],
        "viento": v,
        "cortes": c,
    }


def centro(fecha: dt.date, desde_h: int):
    """Momento central de una franja (desde + 1,5 h)."""
    return dt.datetime(fecha.year, fecha.month, fecha.day, desde_h, tzinfo=C.TZ) + dt.timedelta(hours=C.FRANJA_HORAS / 2)
