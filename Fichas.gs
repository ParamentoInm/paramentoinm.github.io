/**
 * Fichas Paramento: publica la hoja "Inmuebles" para las fichas de GitHub Pages.
 * Va como un archivo más (Fichas.gs) en el mismo proyecto de Apps Script del bot.
 *
 * Instalar una sola vez:
 *  1. Pega este archivo en el proyecto del bot (Archivo + > Secuencia de comandos > "Fichas").
 *  2. Ejecuta compartirFotos() una vez (deja las fotos visibles con el link).
 *  3. Implementar > Nueva implementación > Aplicación web.
 *     Ejecutar como: yo. Quién tiene acceso: cualquier usuario.
 *  4. Copia la URL que termina en /exec y pégala en config.js del repo paramento-fichas.
 *
 * Qué se publica: solo inmuebles en estado Disponible, y solo datos para el cliente.
 * Nunca se publican origen, fuente, valor comercial, regla de tercerías ni la columna Notas
 * (que es interna). Para notas visibles en la ficha usa la columna "Notas ficha".
 */
const FICHAS = {
  url: 'https://anasalas2002-stack.github.io/paramento-fichas/ficha/',
  // Columnas opcionales que puedes agregar a la hoja Inmuebles:
  descripcion: 'Descripción ficha',   // 1 o 2 párrafos para el cliente
  notasFicha: 'Notas ficha',          // hasta 3 notas, una por línea
  vista: 'Vista',
  caracteristicas: 'Características', // separadas por coma
  minutosCache: 5,
};

/** Link público de la ficha de un código. El bot lo usa al guardar un inmueble. */
function linkFicha_(codigo) { avisarGitHub_(); return FICHAS.url + codigo + '/'; }

/**
 * Opcional: pide a GitHub que genere ya la página de la ficha (con su vista previa para WhatsApp).
 * Sin esto se genera sola en máximo 15 minutos. Para activarlo, en Configuración del proyecto >
 * Propiedades de la secuencia de comandos agrega GITHUB_TOKEN (token con permiso "Contents: write"
 * sobre el repo) y GITHUB_REPO (por ejemplo anasalas2002-stack/paramento-fichas).
 */
function avisarGitHub_() {
  const p = PropertiesService.getScriptProperties();
  const token = p.getProperty('GITHUB_TOKEN'), repo = p.getProperty('GITHUB_REPO');
  const cache = CacheService.getScriptCache();
  if (!token || !repo || cache.get('avisoGitHub')) return;
  cache.put('avisoGitHub', '1', 60);
  try {
    UrlFetchApp.fetch('https://api.github.com/repos/' + repo + '/dispatches', {
      method: 'post', contentType: 'application/json', muteHttpExceptions: true,
      headers: { Authorization: 'Bearer ' + token, Accept: 'application/vnd.github+json' },
      payload: JSON.stringify({ event_type: 'fichas' }),
    });
  } catch (e) { /* la generación cada 15 minutos lo cubre */ }
}

function doGet() {
  const cache = CacheService.getScriptCache();
  const guardado = cache.get('fichas');
  const json = guardado || JSON.stringify({ inmuebles: inmueblesPublicos_(), generado: new Date().toISOString() });
  if (!guardado && json.length < 95000) cache.put('fichas', json, FICHAS.minutosCache * 60);
  return ContentService.createTextOutput(json).setMimeType(ContentService.MimeType.JSON);
}

function inmueblesPublicos_() {
  const t = tabla_(HOJA.inmuebles);
  const val = (f, col) => (t.idx[col] == null ? null : vacio_(f[t.idx[col]]));
  const num = (f, col) => { const v = val(f, col); return v == null || isNaN(Number(v)) ? null : Number(v); };
  const bool = (f, col) => { const v = val(f, col); if (v == null) return null; return /^s[ií]|^true$/i.test(String(v)); };
  return t.filas
    .filter(f => val(f, COL.codigo) && String(val(f, COL.estado)).toLowerCase() === 'disponible')
    .map(f => {
      const codigo = String(val(f, COL.codigo)).toUpperCase();
      const notas = String(val(f, FICHAS.notasFicha) || '').split(/\n+/).map(s => s.trim()).filter(Boolean).slice(0, 3);
      const carac = String(val(f, FICHAS.caracteristicas) || '').split(/[,\n]+/).map(s => s.trim()).filter(Boolean);
      return {
        codigo: codigo, estado: 'Disponible',
        operacion: val(f, COL.operacion), tipo: val(f, COL.tipo), barrio: val(f, COL.barrio),
        ubicacion: val(f, COL.ubicacion),
        precio_venta_millones: num(f, COL.precio), canon_mensual_millones: num(f, COL.canon),
        m2: num(f, COL.area), habitaciones: num(f, COL.hab), banos: num(f, COL.banos),
        estudio: bool(f, COL.estudio), parqueaderos: num(f, COL.parq), terraza: bool(f, COL.terraza),
        mascotas: bool(f, COL.mascotas), ascensor: bool(f, COL.ascensor), piso: val(f, COL.piso),
        estrato: val(f, COL.estrato), administracion_millones: num(f, COL.admin),
        seguridad: val(f, COL.vigilancia), cuarto_servicio: val(f, COL.servicio),
        vista: val(f, FICHAS.vista), especial: val(f, COL.especial),
        descripcion: val(f, FICHAS.descripcion), notas: notas, caracteristicas: carac,
        responsable: val(f, COL.responsable),
        fotos: fotosDe_(val(f, COL.fotos)),
      };
    });
}

/** URLs públicas de las fotos de la carpeta del inmueble, en orden por nombre. */
function fotosDe_(urlCarpeta) {
  const id = String(urlCarpeta || '').match(/folders\/([\w-]+)/);
  if (!id) return [];
  try {
    const it = DriveApp.getFolderById(id[1]).getFiles(), fotos = [];
    while (it.hasNext()) { const a = it.next(); if (/^image\//.test(a.getMimeType())) fotos.push([a.getName(), a.getId()]); }
    return fotos.sort((a, b) => a[0].localeCompare(b[0])).map(x => 'https://lh3.googleusercontent.com/d/' + x[1] + '=w1600');
  } catch (e) { return []; }
}

/** Ejecutar una vez: deja visibles con el link las carpetas de fotos que ya existen. */
function compartirFotos() {
  const it = DriveApp.getFoldersByName(AJUSTES.carpetaFotos);
  if (!it.hasNext()) return;
  const sub = it.next().getFolders();
  while (sub.hasNext()) compartirCarpeta_(sub.next());
}
function compartirCarpeta_(dir) {
  dir.setSharing(DriveApp.Access.ANYONE_WITH_LINK, DriveApp.Permission.VIEW);
  const f = dir.getFiles();
  while (f.hasNext()) f.next().setSharing(DriveApp.Access.ANYONE_WITH_LINK, DriveApp.Permission.VIEW);
}

function vacio_(v) { return v === '' || v == null ? null : v; }
