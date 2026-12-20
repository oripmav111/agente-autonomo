# Agente autónomo

Agente diario para GitHub Actions. Ejecuta comprobaciones predefinidas, registra
el resultado en `LOG.md` y envía un reporte de texto plano mediante Resend.
Si una comprobación falla, puede solicitar un único parche a un modelo gratuito
de OpenRouter, aplicarlo temporalmente y repetir la comprobación. Un cambio
que pasa queda en el checkout del runner y se publica como artefacto para
revisión; el workflow no lo confirma ni lo sube al repositorio.

## Requisitos

- Python 3.12 en GitHub Actions.
- Una cuenta de GitHub con Actions habilitado.
- Claves de OpenRouter y Resend guardadas como secretos del repositorio.
- Un remitente verificado en Resend, configurado como variable de repositorio.

## Configuración en GitHub

En **Settings → Secrets and variables → Actions**, crea estos secretos:

- `OPENROUTER_API_KEY`: clave de OpenRouter. Solo se usa para la revisión
  `gptme` de solo lectura y para solicitar un parche si una comprobación falla.
- `RESEND_API_KEY`: clave de Resend, disponible solo para el paso que envía el
  reporte.

En **Variables**, crea `RESEND_FROM_EMAIL` con una dirección remitente verificada
en tu cuenta de Resend. No se incluye un remitente de ejemplo para evitar
intentar enviar desde un dominio no autorizado.

El destinatario del reporte está definido en `scripts/notify.py`:
`kalyadm542@gmail.com`.

## Ejecución

El workflow `.github/workflows/agente-diario.yml` se ejecuta diariamente a las
12:00 UTC. También puede iniciarse manualmente desde **Actions**. La opción
`send_welcome` está desactivada por defecto; actívala solo si quieres enviar el
correo de bienvenida.

El agente no requiere `root`. Sus únicas tareas ejecutables se especifican
como identificadores (`run-tests` y `check-syntax`) en `TAREAS.md`; no acepta
comandos de shell arbitrarios. Ejecuta siempre las pruebas. Si una comprobación
falla, hace como máximo una solicitud al modelo gratuito configurado y solo
considera diffs para archivos Python existentes bajo `scripts/`. Si el parche
no pasa la comprobación, lo revierte. No concede permisos de escritura a
GitHub Actions y nunca hace commit o push automático.

Para comprobar localmente sin llamadas a OpenRouter o Resend:

```bash
python3 scripts/daemon_autonomo.py --dry-run
python3 -m unittest discover -s tests
```

`scripts/notify.py` puede enviar el correo de bienvenida si se ejecuta
explícitamente con `RESEND_API_KEY` y `RESEND_FROM_EMAIL` configurados.
