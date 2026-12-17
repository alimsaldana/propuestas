# Webs de clientes

Cuando una clínica compra, su web final vive en **un repositorio propio**, con su dominio. Así cada cliente queda separado, la muestra sigue intacta en este repositorio y puedes entregarle el repositorio si algún día lo pide.

## Pasos para entregar

1. **Ajusta la muestra.** Cambia lo que pidió la clínica en `<slug>/datos.json` (textos, fotos, reseñas reales) y vuelve a generarla:
   `python3 plantilla/generar.py muestra <slug>`
2. **Prepara la web final.**
   `python3 plantilla/entregar.py <slug> <dominio> ../web-<slug>`
   Eso deja una carpeta lista: sin el aviso de propuesta, sin `noindex`, con `CNAME`, `robots.txt` abierto y el dominio en las etiquetas para compartir. También anota el dominio en `clinicas.csv`.
3. **Crea el repositorio del cliente** en tu cuenta de GitHub, por ejemplo `web-<slug>`, y sube esa carpeta.
4. **Activa GitHub Pages** en ese repositorio: Settings, Pages, rama `main`, carpeta raíz. En "Custom domain" pon el dominio y marca "Enforce HTTPS" cuando aparezca.
5. **Apunta el dominio** desde donde se compró:
   - Para `clinica.pe` sin www: cuatro registros A a `185.199.108.153`, `185.199.109.153`, `185.199.110.153` y `185.199.111.153`.
   - Para `www.clinica.pe`: un registro CNAME a `alimsaldana.github.io`.
6. **Revisa** que abra en `https://<dominio>/` en el celular y en la computadora, y que el botón de WhatsApp lleve al número correcto.
7. **Marca la entrega:**
   `python3 plantilla/generar.py estado <slug> entregada`

## Si además lleva chatbot

El código y el flujo del bot de ese cliente van en `chatbots/<slug>/`. Ver `chatbots/README.md`.

## Clientes

| Clínica | Repositorio | Dominio | Entregada |
|---|---|---|---|
| | | | |
