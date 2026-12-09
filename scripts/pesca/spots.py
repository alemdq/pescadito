"""Los spots: ubicación, reparo según de dónde sopla el viento y especies.

reparo = qué parte del viento tapa el spot (0 = nada, 1 = todo) para cada rumbo.
Son estimaciones por la forma de la costa: conviene ajustarlas con salidas reales.

coord_fuente dice de dónde sale cada coordenada:
  "publicada"   → tomada de una fuente publicada (ver README)
  "aproximada"  → ubicada a ojo; confirmar en el lugar
"""

SPOTS = [
    {
        "id": "camet", "nombre": "Piletones de Camet", "corto": "Camet",
        "lat": -37.955, "lon": -57.523, "coord_fuente": "aproximada",
        "especies": ["corvina", "pescadilla", "tiburón de noche"],
        "reparo": {"N": 0.3, "NE": 0.1, "E": 0.0, "SE": 0.1, "S": 0.3, "SO": 0.6, "O": 0.8, "NO": 0.6},
    },
    {
        "id": "iglesia", "nombre": "Punta Iglesia", "corto": "P. Iglesia",
        "lat": -37.9995, "lon": -57.544, "coord_fuente": "aproximada",
        "especies": ["pejerrey", "pescadilla"],
        "reparo": {"N": 0.2, "NE": 0.1, "E": 0.1, "SE": 0.5, "S": 0.7, "SO": 0.6, "O": 0.7, "NO": 0.4},
    },
    {
        "id": "piedras", "nombre": "Punta Piedras", "corto": "P. Piedras",
        "lat": -38.0075, "lon": -57.5375, "coord_fuente": "aproximada",
        "especies": ["pescadilla", "brótola", "corvina", "chucho"],
        "reparo": {"N": 0.3, "NE": 0.2, "E": 0.1, "SE": 0.4, "S": 0.7, "SO": 0.7, "O": 0.7, "NO": 0.5},
    },
    {
        "id": "norte", "nombre": "Escollera Norte", "corto": "Esc. Norte",
        "lat": -38.0364, "lon": -57.5250, "coord_fuente": "publicada",
        "especies": ["pejerrey", "corvina", "pescadilla"],
        "reparo": {"N": 0.1, "NE": 0.1, "E": 0.2, "SE": 0.5, "S": 0.8, "SO": 0.85, "O": 0.8, "NO": 0.4},
    },
    {
        "id": "sur", "nombre": "Escollera Sur", "corto": "Esc. Sur",
        "lat": -38.0445, "lon": -57.5205, "coord_fuente": "aproximada",
        "especies": ["pejerrey", "anchoa de banco"],
        "reparo": {"N": 0.8, "NE": 0.7, "E": 0.3, "SE": 0.1, "S": 0.1, "SO": 0.3, "O": 0.7, "NO": 0.8},
    },
    {
        "id": "mogotes", "nombre": "Punta Mogotes", "corto": "Mogotes",
        "lat": -38.064, "lon": -57.545, "coord_fuente": "aproximada",
        "especies": ["corvina", "burriqueta"],
        "reparo": {"N": 0.7, "NE": 0.5, "E": 0.1, "SE": 0.0, "S": 0.1, "SO": 0.5, "O": 0.8, "NO": 0.8},
    },
    {
        "id": "faro", "nombre": "Playas del Faro", "corto": "Faro",
        "lat": -38.0917, "lon": -57.5450, "coord_fuente": "publicada",
        "especies": ["corvina negra", "lenguado"],
        "reparo": {"N": 0.6, "NE": 0.4, "E": 0.1, "SE": 0.0, "S": 0.1, "SO": 0.4, "O": 0.8, "NO": 0.7},
    },
]

RUMBOS = ["N", "NE", "E", "SE", "S", "SO", "O", "NO"]


def validar():
    """Revisa que cada spot tenga reparo para los 8 rumbos y valores entre 0 y 1."""
    ids = set()
    for s in SPOTS:
        assert s["id"] not in ids, f"id repetido: {s['id']}"
        ids.add(s["id"])
        assert set(s["reparo"]) == set(RUMBOS), f"{s['id']}: faltan rumbos"
        assert all(0 <= v <= 1 for v in s["reparo"].values()), f"{s['id']}: reparo fuera de 0–1"
        assert -38.2 < s["lat"] < -37.8 and -57.7 < s["lon"] < -57.4, f"{s['id']}: coordenada fuera de Mar del Plata"
    return True
