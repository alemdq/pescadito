# Registro compartido de "¿cómo te fue?"

Un Worker de Cloudflare con una base D1 junta las respuestas de todos. No guarda nombres ni ubicaciones; cada celu queda como un código anónimo. Para un grupo de amigos alcanza con el plan gratuito de Cloudflare.

Mientras no esté instalado, la web guarda las respuestas en cada celu. Cuando el registro esté listo, las manda solas.

## Instalarlo (una sola vez, desde la Mac)

1. **Cuenta de Cloudflare:** entrá a https://dash.cloudflare.com/sign-up y creá una cuenta gratuita. Confirmá el mail.
2. **Node:** abrí **Terminal** (Spotlight → "Terminal") y escribí `node --version`. Si dice "command not found", instalalo desde https://nodejs.org (botón **LTS**) y volvé a abrir la Terminal.
3. **Entrar a la carpeta:** si todavía no tenés el proyecto en la Mac, bajalo con `git clone https://github.com/alemdq/pescadito.git ~/pescadito`. Después: `cd ~/pescadito/registro`.
4. **Conectar con tu cuenta:** `npx wrangler login`. Se abre el navegador: tocá **Allow**. Si pregunta si instala `wrangler`, respondé `y`.
5. **Crear la base:** `npx wrangler d1 create pesca-mdp`.
   - La respuesta trae una línea `database_id = "…"`. Copiá ese código.
6. **Pegar el código:**
   1. Abrí `wrangler.toml` con TextEdit. En Finder: carpeta `pescadito` → `registro` → clic derecho sobre `wrangler.toml` → **Abrir con** → **TextEdit**.
   2. Reemplazá `PEGAR-ACA-EL-ID-QUE-DA-wrangler-d1-create` por el código que copiaste y guardá con ⌘S.
   3. En la misma línea `ORIGEN_PERMITIDO`, dejá `https://alemdq.github.io`. Es la dirección de la web sin la parte del repo. Cambiala solo si la web queda en otra dirección.
7. **Crear la tabla:** `npx wrangler d1 execute pesca-mdp --remote --file=schema.sql`.
8. **Clave para anonimizar (opcional, recomendado):** `npx wrangler secret put SAL`. Escribí una palabra cualquiera y Enter.
9. **Publicar:** `npx wrangler deploy`. Al final muestra una dirección como `https://pesca-mdp-registro.TU-USUARIO.workers.dev`. Copiala.
10. **Probar:** abrí esa dirección + `/resumen` en el navegador. Tiene que decir `{"total":0,"filas":[]}`.
11. **Conectar la web:**
    1. Abrí `web/config.js` con TextEdit.
    2. Pegá la dirección entre las comillas: `window.PESCA_FEEDBACK_URL = 'https://pesca-mdp-registro.TU-USUARIO.workers.dev';`. Guardá.
    3. En la Terminal: `cd ..`, después `git add web/config.js` y `git commit -m "Conectar registro compartido"`.
    4. Por último, `git push`.
12. **Reporte de calibración:** en GitHub, en el repo, andá a **Settings** → **Secrets and variables** → **Actions** → pestaña **Variables** → **New repository variable**.
    - **Name:** `REGISTRO_URL`.
    - **Value:** la misma dirección del paso 9.
    - Tocá **Add variable**.

    Desde la próxima corrida, la web muestra cuántas veces picó con cada categoría.

## Probarlo sin Cloudflare

```
node registro/prueba.mjs
```

Corre el Worker contra SQLite en memoria, con el mismo `schema.sql`. Necesita Node 22 o más nuevo.
