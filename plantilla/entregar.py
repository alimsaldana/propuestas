#!/usr/bin/env python3
"""Prepara la web final de un cliente a partir de su muestra.

  python3 plantilla/entregar.py <slug> <dominio> [carpeta-destino]

Ejemplo:
  python3 plantilla/entregar.py dra-ana-romero draanaromero.pe ../web-dra-ana-romero

Crea una carpeta lista para subir a un repositorio nuevo del cliente:
  - copia index.html, img/ y assets/ (rutas ../assets pasan a assets/)
  - quita el aviso "Propuesta de diseño" y la etiqueta noindex
  - escribe CNAME con el dominio y robots.txt que permite indexar
  - pone la dirección del dominio en og:url y og:image
  - anota el dominio en clinicas.csv (columna web_final)
No toca la muestra publicada ni cambia su estado: marca "entregada" tú
cuando la web ya esté en línea.
"""
import os, re, shutil, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from generar import RAIZ, BASE_URL, leer_csv, guardar_csv


def entregar(slug, dominio, destino=None):
    dominio = dominio.strip().lower()
    dominio = re.sub(r"^https?://", "", dominio).strip("/")
    if not re.fullmatch(r"[a-z0-9.-]+\.[a-z]{2,}", dominio):
        raise SystemExit(f"El dominio no se ve bien: {dominio}. Escríbelo así: draanaromero.pe")
    origen = os.path.join(RAIZ, slug)
    if not os.path.isfile(os.path.join(origen, "index.html")):
        raise SystemExit(f"No existe la muestra {slug}/index.html")
    destino = os.path.abspath(destino or os.path.join(os.path.dirname(RAIZ), f"web-{slug}"))
    if destino == RAIZ or destino.startswith(RAIZ + os.sep):
        raise SystemExit("Elige una carpeta destino fuera de este repositorio, para no mezclar la web del cliente con las muestras.")
    if os.path.exists(destino) and os.listdir(destino):
        raise SystemExit(f"La carpeta {destino} ya tiene archivos. Usa otra o vacíala tú.")
    os.makedirs(destino, exist_ok=True)

    h = open(os.path.join(origen, "index.html"), encoding="utf-8").read()
    h = h.replace("../assets/", "assets/")
    h = re.sub(r'\s*<meta name="robots" content="noindex, nofollow">', "", h)
    h = re.sub(r'\s*<div class="ribbon-demo">.*?</div>', "", h, flags=re.S)
    h = h.replace(f"{BASE_URL}/{slug}/", f"https://{dominio}/")
    open(os.path.join(destino, "index.html"), "w", encoding="utf-8").write(h)

    if os.path.isdir(os.path.join(origen, "img")):
        shutil.copytree(os.path.join(origen, "img"), os.path.join(destino, "img"))
    if os.path.isfile(os.path.join(origen, "vista.jpg")):
        shutil.copy(os.path.join(origen, "vista.jpg"), os.path.join(destino, "vista.jpg"))
    shutil.copytree(os.path.join(RAIZ, "assets"), os.path.join(destino, "assets"))
    open(os.path.join(destino, "CNAME"), "w").write(dominio + "\n")
    open(os.path.join(destino, "robots.txt"), "w").write(f"User-agent: *\nAllow: /\n")
    open(os.path.join(destino, ".nojekyll"), "w").close()

    filas = leer_csv()
    fila = next((r for r in filas if r["slug"] == slug), None)
    if fila is not None:
        fila["web_final"] = f"https://{dominio}/"
        guardar_csv(filas)

    print(f"Lista en {destino}")
    print("Siguientes pasos (detalle en clientes/README.md):")
    print(f"  1. Crea el repositorio del cliente en GitHub y sube esta carpeta.")
    print(f"  2. Activa GitHub Pages en ese repositorio y apunta el DNS de {dominio} a GitHub.")
    print(f"  3. Cuando abra en https://{dominio}/ marca: python3 plantilla/generar.py estado {slug} entregada")


if __name__ == "__main__":
    if len(sys.argv) < 3:
        raise SystemExit(__doc__)
    entregar(sys.argv[1], sys.argv[2], sys.argv[3] if len(sys.argv) > 3 else None)
