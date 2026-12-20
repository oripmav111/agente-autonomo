# Supuestos

- Se usará `openrouter/prime-intellect/intellect-4:free`, que figura con precio cero en el catálogo público de OpenRouter consultado durante la configuración. No habrá fallback de pago.
- Se permiten hasta tres intentos de parche por tarea fallida; cada parche debe pasar la comprobación correspondiente y un fallo revierte sus cambios.
- Las reparaciones aprobadas se publican solo en ramas `fix/` desde GitHub Actions y nunca se mezclan automáticamente en `main`.
- Los reportes semanales se identifican por semana ISO para evitar issues y correos duplicados en reintentos.
- El generador de contenido produce un único borrador por solicitud; no publica ni interactúa con plataformas.
- El workflow semanal requiere `issues: write`; el diario requiere `contents: write` únicamente para publicar ramas `fix/`.
- `RESEND_FROM_EMAIL` se configura como variable de repositorio y debe ser un remitente verificado en Resend.
- El correo de bienvenida solo se envía al activar explícitamente `send_welcome` en una ejecución manual.
