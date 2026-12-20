# JARVIS — asistente de oportunidades con revisión humana

JARVIS recopila oportunidades desde feeds allowlisted, calcula ROI solo cuando
hay cifras suficientes, procesa ideas sin ejecutar su contenido y genera
borradores locales. No aplica a empleos, no publica, no cobra y no opera
cuentas externas. Los USD 100/semana son una meta, no una promesa.

La especificación por fases está en [ORDEN_MAESTRA_V7.md](./ORDEN_MAESTRA_V7.md);
el runtime preexistente se documenta en [ORDEN_MAESTRA_JARVIS.md](./ORDEN_MAESTRA_JARVIS.md).
Las decisiones conservadoras y fuentes no disponibles están en
[SUPUESTOS.md](./SUPUESTOS.md).

## Configuración

En **Settings → Secrets and variables → Actions**, configura solo lo que
habilites:

**Secrets**

- `OPENROUTER_API_KEY`: modelo `:free` únicamente.
- `RESEND_API_KEY`: reportes por correo.
- `GEMINI_API_KEY`: opcional; requiere verificar/habilitar nivel gratuito con
  `GEMINI_FREE_TIER_CONFIRMED=true`.
- `GROQ_API_KEY`: opcional; requiere verificación humana y
  `GROQ_FREE_TIER_CONFIRMED=true`.
- `HF_TOKEN`: solo usar con `HF_FREE_TIER_CONFIRMED=true` después de que el
  dueño compruebe una cuota gratuita efectiva. La documentación actual indica
  que las cuentas Free no reciben créditos de inferencia; déjalo sin configurar.
- `STRIPE_SECRET_KEY`: opcional y solo para Checkout opt-in; rota antes de usar
  una clave expuesta. No pegarla en código, chat, logs o Issues.
- `STRIPE_PRICE_ID`: opcional; identifica el precio de Stripe.
- `STRIPE_WEBHOOK_SECRET`: opcional para verificar webhooks.

**Variables**

- `RESEND_FROM_EMAIL`: remitente verificado de Resend.
- `GEMINI_MODEL` / `GROQ_MODEL`: modelo gratuito actualmente habilitado por el
  proveedor, comprobado por el dueño.
- `HF_MODEL`: solo si Hugging Face ofrece una cuota gratuita verificada para la
  cuenta.

Actions proporciona `GITHUB_TOKEN`; no lo guardes como secreto. El ciclo solo
puede publicar estado allowlisted en `jarvis/state`; las reparaciones van a
`fix/`. No se escribe automáticamente en `main`.

## Workflows

- `jarvis-ciclo.yml`: cada 4 horas, por `repository_dispatch` (`jarvis-tick`)
  y manual; procesa ideas, oportunidades,
  puntuación, un borrador limitado, dashboard, notificación y estado.
- `doctor-reparacion.yml`: diario; restaura estado, ejecuta pruebas, intenta
  hasta tres reparaciones y publica solo estado allowlisted en `jarvis/state`;
  cualquier código reparado queda en `fix/`.
- `reporte-semanal.yml`: domingo 18:00 UTC, correo y issue semanal idempotente.
- `dashboard-pages.yml`: despliega el dashboard estático desde `jarvis/state`.

Schedules pueden retrasarse y están sujetos a límites de Actions; no hay un
proceso permanente en ejecución.

## Datos y revisión

Edita `OBJETIVO.md`, `IDEAS_INBOX.md` y `TAREAS.md` en `main`. La bandeja `idea`
y archivos de entrada son no confiables: ideas bloqueadas por riesgo se
clasifican, nunca ejecutan. Para puntuar una oportunidad, completa manualmente
los campos `payout_potential_usd`, `success_probability`, `effort_hours` y
`risk_factor` en `OPORTUNIDADES.json`; si faltan, no se inventa el ROI.

Los borradores viven en `drafts/` en la rama `jarvis/state`; requieren revisión
humana. Issues y dashboard pueden ser públicos si el repositorio es público;
no pongas información confidencial en ellos.
Tras 42 ciclos sin tracción, la estrategia activa se depreca y el sistema pivota
a la alternativa puntuada de mayor ROI; sin alternativa calculable, pasa a
borradores de ideas digitales, sin afirmar demanda o ingresos.

Paper trading usa datos CSV locales/sintéticos y nunca conecta a exchange ni
wallet. Bug bounty se limita a fuentes públicas pasivas y borradores sobre
observaciones humanas; no se ejecutan scans ni pruebas.

## Primera prueba manual

1. Sube el commit a `main`.
2. En **Actions**, selecciona **JARVIS ciclo**, elige `main` y pulsa **Run
   workflow** con `dry_run=true` para validar sin llamadas externas. Para el
   primer ciclo real, configura las claves necesarias y establece `dry_run=false`.
3. Para el dashboard, ejecuta **JARVIS dashboard** una vez; Pages debe estar
   habilitado en Settings → Pages con fuente GitHub Actions. En ejecución
   manual, `publish` debe ser `true`.
4. El correo real requiere `RESEND_API_KEY` y `RESEND_FROM_EMAIL`. Si no están,
   la ejecución omite correo, registra el motivo y continúa.

El modelo OpenRouter usa por defecto `prime-intellect/intellect-4:free`; añade
`OPENROUTER_API_KEY` como GitHub Secret para habilitarlo. El router rechaza
modelos OpenRouter que no terminen en `:free`. Otros proveedores solo se
habilitan cuando su cuenta tiene gratuidad comprobada y su variable
`*_FREE_TIER_CONFIRMED` está en `true`.

El workflow semanal permite un `dry_run=true` predeterminado. Para crear el
issue y enviar el correo manualmente, ejecuta **JARVIS reporte semanal** con
`dry_run=false`.

## Validación local

```bash
python3 guardrails/check.py
python3 scripts/init_db.py
python3 scripts/brain.py init
python3 scripts/brain.py stats
python3 scripts/brain.py remember --type observacion --text "Prueba local"
python3 scripts/brain.py recall --text "Prueba local"
python3 -m unittest discover -s tests -v
python3 scripts/jarvis_core.py --dry-run
python3 scripts/model_router.py --dry-run
python3 scripts/income_scout.py --dry-run
python3 scripts/ideas_intake.py --dry-run
python3 scripts/doctor_agent.py --dry-run
python3 scripts/dashboard_agent.py --dry-run
python3 scripts/memoria_resumen.py --dry-run
python3 scripts/foros_scanner.py --dry-run
python3 scripts/product_packager.py drafts/example.md --dry-run
python3 scripts/seo_traffic_engine.py --dry-run
python3 scripts/traffic_distributor.py --dry-run
python3 scripts/lead_hunter.py --dry-run
python3 scripts/conversion_tracker.py --dry-run
python3 scripts/ab_tester.py --dry-run
python3 scripts/income_activator.py --dry-run
python3 scripts/ingresos.py --dry-run
python3 scripts/persuasion_agent.py --text "Texto honesto" --dry-run
python3 scripts/treasury_agent.py --dry-run
python3 scripts/decision_engine.py --dry-run
python3 scripts/calibrador.py --dry-run
python3 scripts/stripe_integration.py --dry-run
```

Los comandos `remember` escriben memoria solo en SQLite local; los modos
`--dry-run` no contactan servicios ni persisten cambios. Las bases SQLite y WAL
locales están excluidas de Git; su persistencia entre runners se
integrará en una fase posterior. Brain usa FTS5; no descarga modelos ni instala
dependencias vectoriales. Para consolidación con modelo se requiere el flag
explícito `--use-model` y un proveedor gratuito habilitado.
