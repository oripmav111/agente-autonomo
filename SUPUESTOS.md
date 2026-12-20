# Supuestos

- Se usará `openrouter/prime-intellect/intellect-4:free`, que figura con precio cero en el catálogo público de OpenRouter consultado durante la configuración. No habrá fallback a modelos de pago; si deja de estar disponible, la ejecución fallará sin seleccionar un modelo de pago.
- La ejecución diaria de `gptme` será de solo lectura y producirá un resumen en los logs de Actions; no editará archivos ni ejecutará comandos.
- El correo de bienvenida solo se enviará cuando una ejecución manual del workflow active explícitamente la opción `send_welcome`.
- `RESEND_FROM_EMAIL` se configurará como variable de repositorio de GitHub Actions y debe corresponder a un remitente verificado en Resend.
- El agente ejecutará solo las tareas predefinidas `run-tests` y `check-syntax`; no interpretará texto de tareas como comandos.
- OpenRouter solo recibirá código de `scripts/*.py` y salida de pruebas redactada cuando una comprobación falle. No se usará fallback de pago.
- Los parches aprobados por las pruebas quedan en el checkout temporal y como artefacto para revisión; no se confirman ni se suben automáticamente.
- Para el reporte diario, además de los dos secretos solicitados, se requiere la variable de repositorio `RESEND_FROM_EMAIL`; la API de Resend necesita un remitente verificado.
