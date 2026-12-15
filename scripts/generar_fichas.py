"""Genera una página estática por ficha para que WhatsApp muestre su propia vista previa.

WhatsApp, Instagram y Telegram no ejecutan JavaScript: leen las etiquetas og:* del HTML tal
como llega. Por eso ficha/?PR-xx siempre mostraba el título fijo de la plantilla. Este script
crea ficha/PR-xx/index.html con el título, el barrio, el precio y la primera foto de cada
inmueble, y deja que la misma plantilla dibuje la ficha completa en el navegador.

Uso: python scripts/generar_fichas.py --sitio https://usuario.github.io/paramento-fichas/
"""
import argparse
import html
import io
import json
import re
import sys
import urllib.request
from pathlib import Path

from PIL import Image, ImageOps

RAIZ = Path(__file__).resolve().parent.parent
PLANTILLA = RAIZ / "ficha" / "index.html"
REGISTRO = RAIZ / "ficha" / "portadas.json"  # qué foto se usó para cada portada
ANCHO, ALTO = 1200, 630  # proporción que WhatsApp y Facebook muestran grande
CODIGO_OK = re.compile(r"^[A-Z0-9][A-Z0-9-]{0,30}$")


def leer_json(url):
    req = urllib.request.Request(url, headers={"User-Agent": "paramento-fichas"})
    with urllib.request.urlopen(req, timeout=60) as r:
        return json.load(r)


def hoja_apps_script():
    m = re.search(r'PARAMENTO_HOJA\s*=\s*"([^"]+)"', (RAIZ / "config.js").read_text(encoding="utf-8"))
    if not m:
        return []
    try:
        return leer_json(m.group(1)).get("inmuebles") or []
    except Exception as e:  # si la hoja no responde, seguimos con inventario.json
        print(f"Aviso: no se pudo leer la hoja ({e}); uso solo inventario.json", file=sys.stderr)
        return None


def inmuebles():
    """Mezcla la hoja y inventario.json igual que la plantilla: la hoja manda si trae el dato."""
    local = json.loads((RAIZ / "inventario.json").read_text(encoding="utf-8"))
    hoja = hoja_apps_script()
    por_codigo = {x["codigo"]: x for x in local}
    filas = []
    for h in hoja or []:
        base = dict(por_codigo.get(h.get("codigo"), {}))
        for k, v in h.items():
            if v is not None and v != "" and v != []:
                base[k] = v
        filas.append(base)
    filas += [l for l in local if not any(f.get("codigo") == l["codigo"] for f in filas)]
    return filas, hoja is not None


def cop(n):
    return "$" + f"{round(n):,}".replace(",", ".")


def textos(r):
    venta = r.get("operacion") == "Venta"
    tipo = r.get("tipo") or "Inmueble"
    barrio = r.get("barrio") or "Bogotá"
    op = (r.get("operacion") or "").lower()
    titulo = f"{tipo} de {r['m2']:g} m² en {op}, {barrio}" if r.get("m2") else f"{tipo} en {op}, {barrio}"
    precio = r.get("precio_venta_millones") if venta else r.get("canon_mensual_millones")
    partes = []
    if precio:
        partes.append(cop(precio * 1e6) + ("" if venta else " al mes"))
    for campo, una, varias in (("habitaciones", "alcoba", "alcobas"), ("banos", "baño", "baños"), ("parqueaderos", "parqueadero", "parqueaderos")):
        if r.get(campo):
            partes.append(f"{r[campo]:g} {una if r[campo] == 1 else varias}")
    descripcion = " · ".join(partes)
    descripcion = (descripcion + ". " if descripcion else "") + "Paramento Real Estate Advisory, Bogotá."
    return titulo, descripcion


def url_foto(r, sitio):
    fotos = r.get("fotos") or []
    if not fotos:
        return None
    f = fotos[0]
    if re.match(r"^https?:", f):
        return f
    local = RAIZ / "fotos" / r["codigo"] / f
    return local if local.exists() else None


def hacer_portada(origen, destino):
    if isinstance(origen, Path):
        datos = origen.read_bytes()
    else:
        req = urllib.request.Request(origen, headers={"User-Agent": "paramento-fichas"})
        with urllib.request.urlopen(req, timeout=60) as r:
            datos = r.read()
    img = ImageOps.exif_transpose(Image.open(io.BytesIO(datos))).convert("RGB")
    img = ImageOps.fit(img, (ANCHO, ALTO), Image.LANCZOS)
    img.save(destino, "JPEG", quality=80, optimize=True, progressive=True)


def pagina(plantilla, r, sitio, con_portada):
    codigo = r["codigo"]
    titulo, descripcion = textos(r)
    url = f"{sitio}ficha/{codigo}/"
    e = lambda s: html.escape(s, quote=True)
    meta = [
        '<base href="../">',
        f'<link rel="canonical" href="{e(url)}">',
        f'<meta name="description" content="{e(descripcion)}">',
        '<meta property="og:type" content="website">',
        '<meta property="og:locale" content="es_CO">',
        f'<meta property="og:title" content="{e(titulo)}">',
        f'<meta property="og:description" content="{e(descripcion)}">',
        f'<meta property="og:url" content="{e(url)}">',
    ]
    if con_portada:
        img = f"{url}portada.jpg"
        meta += [
            f'<meta property="og:image" content="{e(img)}">',
            f'<meta property="og:image:secure_url" content="{e(img)}">',
            '<meta property="og:image:type" content="image/jpeg">',
            f'<meta property="og:image:width" content="{ANCHO}">',
            f'<meta property="og:image:height" content="{ALTO}">',
            f'<meta property="og:image:alt" content="{e(titulo)}">',
            '<meta name="twitter:card" content="summary_large_image">',
        ]
    meta.append(f"<script>window.FICHA_CODIGO={json.dumps(codigo)}</script>")
    out = re.sub(r"<title>.*?</title>", f"<title>{e(titulo)} · Paramento</title>", plantilla, count=1, flags=re.S)
    # La plantilla trae etiquetas genéricas: se quitan para que no compitan con las de la ficha.
    out = re.sub(r'\s*<meta (?:property="og:(?!site_name)[^"]*"|name="description")[^>]*>', "", out)
    marca = '<meta charset="utf-8">'
    return out.replace(marca, marca + "\n" + "\n".join(meta), 1)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--sitio", required=True, help="URL pública del sitio, terminada en /")
    args = ap.parse_args()
    sitio = args.sitio.rstrip("/") + "/"

    plantilla = PLANTILLA.read_text(encoding="utf-8")
    registro = json.loads(REGISTRO.read_text(encoding="utf-8")) if REGISTRO.exists() else {}
    filas, hoja_ok = inmuebles()
    hechas = []
    for r in filas:
        codigo = str(r.get("codigo") or "").upper()
        if not CODIGO_OK.match(codigo):
            continue
        r["codigo"] = codigo
        carpeta = RAIZ / "ficha" / codigo
        carpeta.mkdir(parents=True, exist_ok=True)
        portada = carpeta / "portada.jpg"
        origen = url_foto(r, sitio)
        clave = str(origen.relative_to(RAIZ)) if isinstance(origen, Path) else origen
        if origen and (registro.get(codigo) != clave or not portada.exists()):
            try:
                hacer_portada(origen, portada)
                registro[codigo] = clave
            except Exception as ex:
                print(f"Aviso: no se pudo hacer la portada de {codigo} ({ex})", file=sys.stderr)
        con_portada = portada.exists()
        (carpeta / "index.html").write_text(pagina(plantilla, r, sitio, con_portada), encoding="utf-8")
        hechas.append(codigo)
    REGISTRO.write_text(json.dumps(registro, ensure_ascii=False, indent=1, sort_keys=True) + "\n", encoding="utf-8")
    print(f"Fichas generadas ({'hoja + inventario' if hoja_ok else 'solo inventario'}): {', '.join(hechas) or 'ninguna'}")


if __name__ == "__main__":
    main()
