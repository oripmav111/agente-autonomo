# Supuestos

- Se usará `openrouter/prime-intellect/intellect-4:free`, que figura con precio cero en el catálogo público de OpenRouter consultado durante la configuración. No habrá fallback a modelos de pago; si deja de estar disponible, la ejecución fallará sin seleccionar un modelo de pago.
- La ejecución diaria de `gptme` será de solo lectura y producirá un resumen en los logs de Actions; no editará archivos ni ejecutará comandos.
- El correo de bienvenida solo se enviará cuando una ejecución manual del workflow active explícitamente la opción `send_welcome`.
- `RESEND_FROM_EMAIL` se configurará como variable de repositorio de GitHub Actions y debe corresponder a un remitente verificado en Resend.
