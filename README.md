# Fichas Paramento

Fichas públicas de los inmuebles de Paramento, en GitHub Pages y sin costo.

- Portada: `https://anasalas2002-stack.github.io/paramento-fichas/`
- Ficha de un inmueble: `https://anasalas2002-stack.github.io/paramento-fichas/ficha/PR-21/`

## Vista previa en WhatsApp

WhatsApp no ejecuta JavaScript, así que lee el título y la foto del HTML tal como llega.
La acción `Vista previa de las fichas` (`.github/workflows/fichas.yml`) corre cada 15 minutos,
lee la hoja y crea `ficha/PR-xx/index.html` y `ficha/PR-xx/portada.jpg` para cada inmueble, con su
título, precio, barrio y primera foto. Se puede correr a mano en la pestaña Actions.

- Comparte siempre el link `ficha/PR-xx/` (el viejo `ficha/?PR-xx` sigue abriendo, pero su vista previa es genérica).
- Si la página de una ficha nueva todavía no existe, `404.html` la abre con la plantilla general.
- Para que se genere al instante y no en 15 minutos, ver `avisarGitHub_()` en `Fichas.gs`.
- WhatsApp guarda la vista previa de cada link: si un link ya se compartió con la vista previa vieja, puede seguir saliendo así en ese chat.

## De dónde salen los datos

La ficha lee la hoja "Inmuebles" de la Base de datos Paramento a través de una aplicación web de Apps Script (`Fichas.gs`).
Cuando el bot de Telegram guarda un inmueble, su ficha existe de inmediato: no hay que publicar nada.

1. Pega `Fichas.gs` en el proyecto de Apps Script del bot y ejecuta `compartirFotos()` una vez.
2. Implementar > Nueva implementación > Aplicación web (ejecutar como: yo; acceso: cualquier usuario).
3. Pega la URL `/exec` en `config.js`.

Mientras `config.js` esté vacío, las fichas salen de `inventario.json` (hoy solo PR-21, con sus fotos en `fotos/PR-21/`).
