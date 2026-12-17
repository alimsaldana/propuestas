# Propuestas: el proceso de ventas de webs para clínicas dentales

Este repositorio lleva cada clínica desde que la encuentras hasta que su web está en línea.

```
encontrada → muestra lista → muestra enviada → respondio → vendida → entregada
                                              (o descartada en cualquier punto)
```

Las muestras se publican solas en `https://alimsaldana.github.io/propuestas/<slug>/` en cuanto llegan a la rama `main`.

> **Ojo: el repositorio es público.** Cualquiera puede leer `clinicas.csv` y los `datos.json`. No pongas aquí precios, notas de conversaciones, teléfonos personales que la clínica no publique ni claves. Eso va en tu hoja de seguimiento privada.

## Cómo se organiza

| Carpeta o archivo | Qué es |
|---|---|
| `index.html` | Tu página de presentación. |
| `<slug>/` | Una carpeta por clínica con su muestra: `index.html`, `datos.json`, `img/` y `vista.jpg`. Se quedan en la raíz para que ningún enlace ya enviado deje de funcionar. |
| `clinicas.csv` | El seguimiento: una fila por clínica con su estado, la fecha del último cambio y sus enlaces. |
| `plantilla/` | La plantilla completa y las herramientas: `generar.py`, `entregar.py`, `estilos.json` (paletas y tipografías), `historial_disenos.json` (para no repetir diseños seguidos) y `ejemplo/datos.json`. |
| `assets/` | Estilos y scripts que usan todas las muestras. No se tocan. |
| `clientes/` | Cómo entregar la web final de un cliente en su propio repositorio y dominio. |
| `chatbots/` | Flujos y código de los asistentes de WhatsApp. |

## El proceso paso a paso

Todo se corre desde la raíz del repositorio. Solo hace falta Python 3.

1. **Encontraste una clínica.**
   `python3 plantilla/generar.py nueva dra-nombre-apellido`
   Crea `dra-nombre-apellido/datos.json` desde el ejemplo y la anota como `encontrada`. El slug va en minúsculas, sin tildes y con guiones.
2. **Llena sus datos.** Copia de su ficha de Google el nombre, la dirección, el teléfono, el horario, la nota y las reseñas (textuales, sin inventar). Pon su foto en `img/`.
3. **Genera la muestra.**
   `python3 plantilla/generar.py muestra dra-nombre-apellido`
   Elige un diseño distinto a los últimos y lo guarda en `datos.json`, así volver a generar no cambia el diseño. La clínica pasa a `muestra lista`. Ábrela en el navegador y revísala antes de enviarla.
4. **La imagen para WhatsApp** (opcional, necesita playwright):
   `python3 plantilla/generar.py vista dra-nombre-apellido`
5. **Publica.** Sube los cambios a `main` y en uno o dos minutos la muestra abre en su enlace.
6. **Anota cada avance:**
   `python3 plantilla/generar.py estado dra-nombre-apellido "muestra enviada"`
   Después `respondio`, `vendida`, `entregada` o `descartada`.
7. **Mira cómo vas:**
   `python3 plantilla/generar.py lista` o `python3 plantilla/generar.py lista vendida`
8. **Vendiste.** Sigue los pasos de `clientes/README.md`. En corto: `python3 plantilla/entregar.py <slug> <dominio>` y subir esa carpeta a un repositorio nuevo.

## Muestras

Todas las muestras usan la plantilla completa (portada, servicios, por qué elegirlos, opiniones, pasos, preguntas, ubicación y botón de WhatsApp).

- Las 20 que nacieron con la versión corta ya tienen su `datos.json` y se regeneraron con la plantilla completa, manteniendo su paleta y tipografía. Aún no tienen reseñas textuales: cuando las agregues en `reviews_list`, aparecen solas.
- Las 18 que ya nacieron completas no tienen `datos.json` todavía; si necesitas cambiarlas, se edita su `index.html` o se les crea uno.

Para volver a generar las que tienen datos: `python3 plantilla/generar.py muestra --todas`
