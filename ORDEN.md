# ORDEN — Controles base del proyecto

La especificación funcional vigente es [ORDEN_MAESTRA_V7.md](./ORDEN_MAESTRA_V7.md),
con el runtime actual y guardrails de [ORDEN_MAESTRA_JARVIS.md](./ORDEN_MAESTRA_JARVIS.md).
En caso de conflicto, se conservan siempre los límites de seguridad, coste
cero, revisión humana y no escritura automática en `main` de ambos documentos.

## 1. Objetivo heredado

Las instrucciones históricas de inicialización se conservan como referencia.
La operación actual se define en `ORDEN_MAESTRA_JARVIS.md`; las tareas antiguas
no autorizan por sí solas nuevos permisos, gastos, publicaciones o escrituras.

No ejecutar envíos de correo ni llamadas pagadas durante la configuración
inicial. Las credenciales se obtienen exclusivamente de GitHub Actions Secrets.

## 2. Protocolo de Inicio

Al comenzar el proyecto:

1. Crear `ESTADO.md` con este contenido inicial:

   ```markdown
   # Estado del proyecto

   - Estado: Inicializado
   - Objetivo: Preparar y ejecutar un agente diario con GitHub Actions.
   - Última actualización: 2026-12-19
   - Próximo paso: Revisar la especificación y validar la configuración.
   ```

2. Crear los siguientes archivos, cada uno con su cabecera y sin entradas:

   - `LOG.md`: `# Registro de actividad`
   - `SUPUESTOS.md`: `# Supuestos`
   - `TAREAS.md`: `# Tareas`

3. Crear las carpetas `.github/workflows/`, `scripts/`, `app/` y `tests/`.

4. Crear `.github/workflows/ciclo-diario.yml` con una ejecución diaria a las
   12:00 UTC (`0 12 * * *`) y permitir ejecución manual. El workflow debe
   ejecutar `gptme`, tareas permitidas y reportes con los secretos requeridos.

5. Crear `scripts/notify.py`, que use la API oficial de Resend para enviar un
   correo de bienvenida a `kalyadm542@gmail.com`. La clave se lee desde la
   variable de entorno `RESEND_API_KEY`. El script no debe enviar el correo
   durante la instalación o validación; solo al ejecutarse explícitamente.

6. Registrar en `SUPUESTOS.md` cualquier decisión necesaria que no esté
   especificada aquí. Preferir la opción de menor alcance y menor costo.

## 3. Restricciones operativas

- El workflow debe ser compatible con GitHub Actions en Ubuntu y Python 3.12.
- Mantener el uso dentro del presupuesto gratuito; no añadir servicios de pago.
- No guardar secretos, tokens ni contraseñas en archivos versionados.
- Validar los cambios sin enviar correos ni iniciar ejecuciones con costo.
- No ejecutar el agente como `root`; dar a GitHub Actions solo los permisos
  mínimos descritos en la sección 7.
- No ejecutar texto arbitrario de `TAREAS.md` como comando de shell.

## 4. Estructura requerida

```text
.github/
  workflows/
    ciclo-diario.yml
    reporte-semanal.yml
app/
scripts/
  auto_reparar.py
  enviar_reporte_diario.py
  generar_contenido.py
  openrouter_client.py
  notify.py
tests/
ESTADO.md
LOG.md
SUPUESTOS.md
TAREAS.md
PENDIENTES_SEMANA.md
```

## 5. Secretos del workflow

Configurar en GitHub Actions los secretos:

- `OPENROUTER_API_KEY`: clave de OpenRouter utilizada por `gptme`.
- `GEMINI_API_KEY`, `GROQ_API_KEY` y `HF_TOKEN` solo se configuran si el dueño
  verifica el nivel gratuito y habilita explícitamente ese proveedor. Hugging
  Face puede requerir créditos de pago.
- `RESEND_API_KEY`: clave de Resend utilizada para correo.
- `GITHUB_TOKEN` lo proporciona GitHub Actions automáticamente; no crear un
  secreto manual para él.

El workflow no debe imprimir los valores de estos secretos en sus logs.

## 6. Notificaciones por correo

### 6.1 Destinatario

Todas las notificaciones al dueño se envían a `kalyadm542@gmail.com` mediante
la API de Resend.

### 6.2 Correo de bienvenida

El correo de bienvenida debe ser texto plano y usar este formato:

- Asunto: `Bienvenido a tu agente diario`
- Cuerpo:

  ```text
  Hola,

  El agente diario quedó configurado y está listo para ejecutarse.

  Recibirás aquí las notificaciones del proyecto.

  — Agente diario
  ```

El remitente debe configurarse con un dominio verificado en Resend. No inventar
ni codificar una dirección de remitente; obtenerla de la variable de entorno
`RESEND_FROM_EMAIL`.

### 6.3 Reporte diario

El agente debe enviar un reporte de texto plano al mismo destinatario, usando
Resend y `RESEND_FROM_EMAIL`. El reporte resume las comprobaciones, tareas
ejecutadas y si se generó una propuesta de parche. No debe incluir claves,
tokens ni valores de secretos.

### 6.4 Reporte semanal

El workflow semanal debe enviar un único resumen por semana ISO y crear como
máximo un issue con el mismo identificador semanal. Los reintentos deben
reutilizar el issue existente y no duplicar el correo marcado como enviado. El
issue no debe incluir secretos ni datos confidenciales y su visibilidad coincide
con la del repositorio.

## 7. Operación autónoma segura

- `scripts/daemon_autonomo.py` debe negarse a ejecutarse con UID 0.
- Las únicas tareas permitidas son identificadores explícitos asociados en el
  código a comandos fijos. No se aceptan argumentos, tuberías, sustituciones ni
  comandos arbitrarios escritos en `TAREAS.md`.
- Ejecutar el conjunto de pruebas como comprobación diaria. Las tareas
  completadas se marcan en `TAREAS.md`; registrar resultados y errores en
  `LOG.md`.
- `scripts/auto_reparar.py` puede hacer como máximo tres intentos de parche por
  comprobación fallida. No se permiten fallbacks que puedan cobrar.
- La propuesta solo puede cambiar archivos Python existentes bajo `scripts/`.
  Rechazar rutas externas, enlaces simbólicos, altas/bajas de archivos,
  cambios de modo, parches binarios o respuestas que no sean diffs válidos.
- Aplicar cada parche temporalmente, repetir la comprobación que falló y
  revertir el parche si sigue fallando. Si pasa en GitHub Actions, conservarlo
  en una rama `fix/` para revisión humana; nunca hacer merge automático a `main`.
- Los workflows diarios solo reciben `contents: write` para publicar ramas
  `fix/` y archivos allowlisted en `jarvis/state`; ninguno puede modificar
  `main` ni conceder permisos de administración.
- El workflow semanal debe enviar un único correo y crear como máximo un issue
  por semana ISO. Sus permisos se limitan a `issues: write` y a `contents:
  write` para guardar estado allowlisted en `jarvis/state`.
- Pasar a OpenRouter solo el código Python permitido y la salida de la
  comprobación fallida, con secretos redactados. No pasar secretos a los
  subprocesos de pruebas.
- `scripts/generar_contenido.py` debe producir un solo borrador por invocación.
  No publica, comenta, da likes, contacta usuarios ni automatiza redes sociales.
- El modo `--dry-run` no debe llamar a OpenRouter ni Resend ni modificar
  archivos.

## 8. Vigencia y Jarvis

Las secciones anteriores describen el arranque y el agente legado. La
arquitectura vigente, los workflows y los guardrails de Jarvis se detallan en
`ORDEN_MAESTRA_JARVIS.md`, que prevalece ante diferencias de nombres,
frecuencia, proveedores o archivos. Se mantiene la prohibición de root,
comandos arbitrarios, pagos, publicaciones y escrituras automáticas en `main`.
La única persistencia automática de Jarvis está limitada a archivos de datos
allowlisted en `jarvis/state`; el contenido y las reparaciones requieren
revisión humana.
