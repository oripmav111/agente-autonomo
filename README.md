# Agente autónomo

Sistema diario y semanal para GitHub Actions. Ejecuta tareas predefinidas,
registra resultados, envía reportes por Resend y puede reparar fallos en ramas
`fix/` después de pasar las pruebas. Las ramas requieren revisión humana y no
se mezclan automáticamente en `main`.

El generador de contenido solo devuelve un borrador de una pieza por llamada;
no publica contenido, envía mensajes ni automatiza interacciones sociales.

## Configuración de GitHub

En **Settings → Secrets and variables → Actions → Secrets**, crea:

- `OPENROUTER_API_KEY`: clave para `gptme`, reparaciones limitadas y generación
  individual de borradores. Solo se usa con el modelo gratuito configurado.
- `RESEND_API_KEY`: clave para los reportes por correo.

En **Variables**, crea `RESEND_FROM_EMAIL` con una dirección remitente verificada
en Resend. Aunque las claves son los únicos secretos requeridos, Resend también
necesita este remitente no secreto.

GitHub Actions proporciona `GITHUB_TOKEN` automáticamente. No lo agregues como
secreto. El workflow diario lo limita a publicar ramas `fix/`; el semanal solo
puede crear issues. Ninguno puede escribir directamente en `main`.

El issue semanal hereda la visibilidad del repositorio. No guardes información
confidencial en `LOG.md`, `TAREAS.md` ni `PENDIENTES_SEMANA.md`.

## Workflows

- `ciclo-diario.yml`: diario a las 12:00 UTC y ejecutable manualmente. Revisa
  el estado con `gptme`, comprueba tareas, intenta hasta tres parches seguros y
  envía un reporte diario. El correo de bienvenida es opcional en la ejecución
  manual mediante `send_welcome`.
- `reporte-semanal.yml`: domingo a las 13:00 UTC y ejecutable manualmente.
  Envía un resumen e intenta crear un issue por semana ISO, evitando duplicados
  en reintentos.

El reparador solo modifica archivos Python existentes bajo `scripts/`, pasa la
comprobación antes de publicar la rama y revierte los cambios si no la supera.
Los subprocesos no reciben secretos. El daemon se niega a ejecutarse como
`root`; no ejecuta comandos arbitrarios.

## Tareas y generación de contenido

`TAREAS.md` solo acepta identificadores exactos: `run-tests` y `check-syntax`.
No evalúa comandos escritos en Markdown.

Para generar un borrador individual:

```bash
python3 scripts/generar_contenido.py "Tema del borrador"
```

El prompt se envía a OpenRouter; no incluyas información confidencial. El
resultado se imprime en pantalla y requiere publicación manual.

## Comprobaciones locales

```bash
python3 scripts/daemon_autonomo.py --dry-run
python3 scripts/auto_reparar.py --dry-run
python3 scripts/enviar_reporte_diario.py --dry-run
python3 -m unittest discover -s tests
```

Los modos `--dry-run` no llaman a OpenRouter o Resend ni modifican archivos.
