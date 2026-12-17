# Chatbots

Aquí se guardan los flujos y el código de los asistentes de WhatsApp que vendas junto con la web.

## Cómo se organiza

- `flujo-citas-dental.md`: el flujo base para agendar citas en una clínica dental. Sirve como punto de partida para cualquier cliente.
- `<slug>/`: una carpeta por cliente que compre bot, con el mismo slug que su muestra. Dentro:
  - `flujo.md`: el flujo adaptado (servicios, horarios, preguntas frecuentes de esa clínica).
  - `codigo/`: el código o la exportación del bot (por ejemplo el JSON de Make o de la plataforma que uses).
  - `notas.md`: cómo está conectado y qué hacer si se cae.

## Antes de subir algo

Este repositorio es **público**. No subas claves de API, tokens, contraseñas, números de cuenta ni conversaciones de pacientes. Guarda esos datos en la plataforma del bot o en un lugar privado, y aquí deja solo el nombre de la variable (por ejemplo `WHATSAPP_TOKEN`).
