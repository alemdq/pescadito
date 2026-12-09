"""Junta clima, olas y mareas en el archivo que lee la web (web/datos.json)."""
import datetime as dt

from . import config as C
from . import fuentes as F
from . import mareas as MA
from . import puntaje as P
from .spots import SPOTS

NOMBRES_DIA = ["lunes", "martes", "miércoles", "jueves", "viernes", "sábado", "domingo"]
NOMBRES_MES = ["enero", "febrero", "marzo", "abril", "mayo", "junio", "julio", "agosto",
               "septiembre", "octubre", "noviembre", "diciembre"]


def _num(x, dec=1):
    return None if x is None else round(float(x), dec)


def resumir(horas_clima, horas_olas):
    """Resume las 3 horas de una franja: viento promedio, ráfaga máxima, lo peor de lluvia y olas."""
    cl = [h for h in horas_clima if h and h.get("wind_speed_10m") is not None]
    if not cl:
        return None
    medio = cl[len(cl) // 2]
    kmh = sum(h["wind_speed_10m"] for h in cl) / len(cl)
    olas = [h.get("wave_height") for h in horas_olas if h and h.get("wave_height") is not None]
    temps = [h.get("sea_surface_temperature") for h in horas_olas if h and h.get("sea_surface_temperature") is not None]
    return {
        "kmh": P.redondear(kmh),
        "raf": P.redondear(max((h.get("wind_gusts_10m") or 0) for h in cl)),
        "grados": P.redondear(medio.get("wind_direction_10m") or 0),
        "rumbo": P.rumbo(medio.get("wind_direction_10m")),
        "lluvia_max": _num(max((h.get("rain") or 0) for h in cl)),
        "prob_max": P.redondear(max((h.get("precipitation_probability") or 0) for h in cl)),
        "temp": _num(sum((h.get("temperature_2m") or 0) for h in cl) / len(cl)),
        "ola_max": _num(max(olas)) if olas else None,
        "agua_temp": _num(sum(temps) / len(temps)) if temps else None,
    }


def armar(ahora: dt.datetime, clima_data, olas_data, mareas_dias, estado):
    pc = F.por_hora(clima_data)
    po = F.por_hora(olas_data)
    sol = F.sol_por_dia(clima_data)
    hoy = ahora.date()
    eventos = MA.eventos(mareas_dias, hoy - dt.timedelta(days=1), hoy + dt.timedelta(days=C.DIAS + 1))

    dias = []
    for i in range(C.DIAS):
        fecha = hoy + dt.timedelta(days=i)
        iso = fecha.isoformat()
        franjas = []
        for fi, desde in enumerate(C.FRANJAS):
            claves = [f"{iso}T{h:02d}:00" for h in range(desde, desde + C.FRANJA_HORAS)]
            clima = resumir([pc.get(k) for k in claves], [po.get(k) for k in claves])
            t = P.centro(fecha, desde)
            comunes = {
                "marea": P.marea(t, eventos),
                "hora": P.hora(t, sol.get(iso)),
                "agua": P.agua(clima["rumbo"]) if clima else None,
                "temporada": P.temporada(fecha.month),
            }
            spots = [P.puntuar(s, clima, comunes) for s in SPOTS] if clima else []
            franjas.append({"i": fi, "desde": desde, "clima": clima, **comunes, "spots": spots})
        dias.append({
            "fecha": iso,
            "largo": f"{NOMBRES_DIA[fecha.weekday()]} {fecha.day} de {NOMBRES_MES[fecha.month - 1]}",
            "corto": NOMBRES_DIA[fecha.weekday()][:3],
            "sol": sol.get(iso),
            "franjas": franjas,
        })

    return {
        "version": 1,
        "generado": ahora.isoformat(timespec="minutes"),
        "fuentes": estado,
        "franjas": C.FRANJAS,
        "categorias": [{"desde": d, "clave": k, "texto": t} for d, k, t in C.CATEGORIAS],
        "pesos": {"marea": C.PESO_MAREA, "viento": C.PESO_VIENTO, "agua": C.PESO_AGUA,
                  "hora": C.PESO_HORA, "temporada": C.PESO_TEMPORADA},
        "cortes": {"lluvia_mm": C.CORTE_LLUVIA_MM, "prob": C.CORTE_PROB_LLUVIA,
                   "ola_m": C.CORTE_OLA_M, "viento_spot": C.CORTE_VIENTO_SPOT},
        "viento_factor_cero": C.VIENTO_FACTOR_CERO,
        "spots": [{k: s[k] for k in ("id", "nombre", "corto", "lat", "lon", "coord_fuente", "especies")} for s in SPOTS],
        "mareas": [{"t": e["dt"].isoformat(timespec="minutes"), "tipo": e["tipo"], "altura": e["altura"]} for e in eventos],
        "dias": dias,
    }
