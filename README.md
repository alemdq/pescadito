# Pesca MdP

Web para decidir **dónde y cuándo pescar en Mar del Plata**: puntaje de 0 a 10 por spot, para hoy y los 6 días siguientes, en franjas de 3 horas. Diseño "Metro amigable".

Proyecto **independiente**: no usa ni modifica el bot de Telegram ni `fishbotWeb`. Del segundo solo se copió el código que lee Open-Meteo y tablademareas.

La dirección de la web no se publica acá a propósito: se comparte solo con el grupo. La página le pide a los buscadores que no la indexen.

## Cómo funciona

- Cada hora, GitHub Actions corre `scripts/actualizar.py`, que hace esto:
  - Pide a Open-Meteo el viento, la lluvia y las olas de 8 días. Son 2 consultas por hora, sin importar cuánta gente entre.
  - Lee las pleamares y bajamares en tablademareas.com **una vez por día** y guarda el mes entero.
  - Calcula el puntaje de cada spot en cada franja y escribe `web/datos.json`.
- La web solo lee `datos.json`. El celu guarda la última copia, así que sin señal igual se ve el último pronóstico.
- Si una fuente falla, se usa lo último guardado y la web lo avisa.
- La caché y el último `datos.json` se guardan en la rama `datos`. Se reescribe cada hora y no acumula historial.

## El puntaje

```
Puntaje = 10 × (0,30 marea + 0,25 viento en el spot + 0,15 agua + 0,15 hora + 0,15 temporada)
```

| Factor | Cómo se calcula |
|---|---|
| Marea | Sube de 0,6 a 1 mientras crece. Vale 1 hasta 1,5 h después de la pleamar, 0,7 al empezar la bajante y 0,35 después. |
| Viento en el spot | Viento × (1 − reparo del spot según de dónde sopla). Vale 1 sin viento y 0 con 25 km/h. |
| Agua | Según de dónde sopla: sur = agua más clara (0,9); este = más turbia (0,35). |
| Hora | Noche 1; amanecer y atardecer (±1,5 h del sol) 0,8; de día 0,45. |
| Temporada | Por mes: noviembre y diciembre 0,95 (corvina); invierno 0,7–0,75 (pejerrey). |

**Cortes (puntaje 0, "quedate en casa"):** más de 3 mm de lluvia en una hora, probabilidad de lluvia del 70 % o más, olas de 1,6 m o más, o más de 20 km/h de viento llegando al spot. Los de lluvia y olas son los mismos del bot.

Todos los números están en `scripts/pesca/config.py`. Los spots, con su reparo para cada rumbo, están en `scripts/pesca/spots.py`.

### Ubicación de los spots

| Spot | Fuente de la coordenada |
|---|---|
| Escollera Norte | publicada (punto de buceo Escollera Norte: −38,0364, −57,5250) |
| Playas del Faro | publicada (Faro Punta Mogotes: −38,0917, −57,5450) |
| Escollera Sur | estimada: mitad entre su arranque (−38,0508, −57,5360) y la boca del puerto (−38,0389, −57,5180) |
| Camet, Punta Iglesia, Punta Piedras, Punta Mogotes | aproximadas |

Para dejarlas exactas, usá **`ubicar.html`**: abrí la web en el celu → abajo, en "¿cómo lo calculamos?", tocá **Marcá su ubicación con el GPS**. Parado en el spot:
1. Elegí el spot y tocá **Usar mi ubicación**. Esperá a que la precisión baje de 20 m.
2. Tocá **Compartir** y mandate la línea que aparece.
3. En `scripts/pesca/spots.py`, reemplazá `lat`, `lon` y `coord_fuente` de ese spot por lo que te mandaste.

### Lo que falta calibrar

- **Reparo de cada spot:** está estimado por la forma de la costa.
- **Pesos:** se ajustan con las respuestas de "¿cómo te fue?". La web y el registro de cada corrida muestran cuántas veces picó con cada categoría. Para verlo en la terminal: `python scripts/calibrar.py https://pesca-mdp-registro.TU-USUARIO.workers.dev`.

## Ponerlo en marcha (una sola vez)

1. **Crear el repo:** en github.com, tocá el **+** arriba a la derecha → **New repository**.
   - **Repository name:** `pescaMdp`.
   - Dejalo en **Public**. GitHub Pages en repos privados necesita un plan pago.
   - No marques ninguna opción de README ni de .gitignore.
   - Tocá **Create repository**.
2. **Subir el código desde la Mac:**
   1. Abrí **Terminal** (Spotlight → "Terminal").
   2. Entrá a la carpeta del proyecto con `cd ~/Downloads/pesca-mdp`, o la carpeta donde la hayas descomprimido.
   3. Corré estos comandos:
      ```
      git remote add origin https://github.com/alemdq/pescaMdp.git
      git push -u origin main
      ```
3. **Activar la web:** en el repo, andá a **Settings** → en la columna izquierda **Pages** → en **Build and deployment** → **Source** elegí **GitHub Actions**.
4. **Primera corrida:** andá a la pestaña **Actions** → a la izquierda **Actualizar pronóstico** → botón **Run workflow** → **Run workflow**. Tarda unos 2 minutos.
5. **Ver la dirección:** volvé a **Settings → Pages**. Arriba aparece "Your site is live at …". Esa es la dirección para compartir con el grupo.

## Correr a mano

En GitHub: pestaña **Actions** → **Actualizar pronóstico** → **Run workflow**.

## Pruebas y vista previa sin internet

```
pip install -r requirements.txt
python -m unittest discover -s tests
node registro/prueba.mjs
python tests/demo.py
python -m http.server -d web 8000
```

Después abrí `http://localhost:8000/?ahora=2026-10-09T11:14`.

- `demo.py` arma datos de ejemplo con mareas reales de octubre de 2026.
- `?ahora=` hace que la web se comporte como si fuera ese momento.
- El mapa usa Leaflet, que viene incluido en `web/vendor/leaflet` (licencia BSD-2). Las teselas son de OpenStreetMap y necesitan internet; sin señal, se ve el plano sin fondo.

## Registro compartido de "¿cómo te fue?"

Está en la carpeta `registro/`: un Worker de Cloudflare con una base D1, con los pasos de instalación en `registro/README.md`. Mientras no esté instalado, cada celu guarda sus respuestas y las manda solo cuando se configure `web/config.js`.

## Si deja de actualizarse

GitHub pausa los procesos programados de un repo público después de 60 días sin actividad y manda un mail. Para reactivarlo: **Actions** → **Actualizar pronóstico** → **Enable workflow**.

## Fuentes

- Clima y olas: [Open-Meteo](https://open-meteo.com/) (CC BY 4.0).
- Mareas: tablademareas.com, válidas como referencia para pesca deportiva y no para navegar.
- Mapa: © colaboradores de OpenStreetMap.
