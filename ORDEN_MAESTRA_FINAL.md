# ORDEN MAESTRA FINAL — JARVIS SUPREMO v8.0

## 1. Misión

JARVIS prepara oportunidades legítimas para `kalyadm542@gmail.com` con GitHub
Actions como motor periódico y Parrot OS como acelerador opcional. El dueño
aporta nicho, revisión humana y cobro aprobado. No se promete ingreso ni
automatización continua.

Coste inicial: $0. Toda compra, publicación externa, propuesta, cobro y prueba
activa requiere aprobación humana explícita.

## 2. Guardrails inmutables

`guardrails/LIMITES.md`, `guardrails/check.py` y `guardrails/HASH.txt` son
inmutables. Cada workflow y merge de automejora ejecuta la verificación.

No está permitido: fraude, phishing, spam, scraping agresivo, bots de views,
pump-and-dump, trading real, wallets, claves privadas, transferencias,
urgencia ficticia, culpa, miedo, testimonios inventados, secretos en Git,
actions externas no aprobadas, Bug Bounty activo fuera de scope o publicación,
cobro y gasto sin aprobación.

## 3. Arquitectura

- Nube: GitHub Actions periódicos y manuales.
- Local: acelerador opcional en Parrot OS.
- Memoria: SQLite WAL + FTS5, con vector/sqlite-vec opcional.
- Resiliencia: DLQ con backoff 1m, 5m, 30m, 2h, 12h y máximo seis intentos,
  heartbeat y doctor con ramas `fix/`.
- Persistencia: solo estado allowlisted en `jarvis/state`; memoria SQLite queda
  fuera de Git.
- Red: allowlist HTTPS y contenido externo delimitado como dato no confiable.

## 4. Modelos y comunicación

Los modelos gratuitos deben estar explícitamente habilitados. Los proveedores
pagados no se habilitan ni pagan automáticamente. El correo se envía solo a
`kalyadm542@gmail.com` mediante Resend. Los reportes incluyen ingresos
verificados, funnel, errores/DLQ, oportunidades, borradores y opciones EV.

Comunicación con JARVIS:

- Issues con etiqueta `idea` o `IDEAS_INBOX.md`.
- `/aprobar`
- `/elegir <id> A|B|C`
- `/aprobar_gasto <id>`

Ningún comando sustituye una configuración o aprobación humana en GitHub.

## 5. Stripe seguro

Una clave Stripe expuesta debe rotarse en Stripe antes de usarla.

- Preferir un Payment Link público guardado en `OBJETIVO.md` como
  `ENLACE_COBRO`.
- No pegar nunca `sk_live_*`, `sk_test_*`, webhook secrets ni claves en chat,
  código, logs, Issues o bases de datos.
- Usar `STRIPE_SECRET_KEY` solo en GitHub Secrets.
- `STRIPE_PRICE_ID` identifica un precio; es opcional.
- `STRIPE_WEBHOOK_SECRET` solo es necesario para verificar un webhook.
- Checkout Session es opt-in y requiere `STRIPE_CHECKOUT_APPROVED=true`.
- Modo test: tarjeta `4242 4242 4242 4242`.
- Cobro live solo después de KYC humano en Stripe.

`stripe_integration.py` lee el enlace o prepara una Checkout Session, nunca
crea cobros reales sin aprobación explícita y nunca registra secretos.

## 6. Revenue engine

Flujo: idea validada → activo vendible → landing con CTA → tráfico orgánico →
conversión → cobro aprobado → medición → pivote o escalado.

Opciones: micro-SaaS, producto digital, freelance, Bug Bounty pasivo,
afiliados y servicios automatizados. No comprar tráfico, enviar spam, usar
bots de views ni mensajes masivos.

- 1 venta: duplicar contenido y valorar subir precio 20%.
- $50/mes: proponer upgrade de modelo.
- $100/mes: proponer segundo producto.
- 30 días sin ventas: deprecar y pivotar.

Toda cifra económica debe indicar fuente o supuesto y separar datos reales de
proyecciones.

## 7. Motor de decisiones

EV corto:

`p_exito * valor_esperado - coste_dinero - coste_tiempo_humano * tarifa_hora`

EV largo agrega periodos y suma riesgos. Probabilidad conservadora:

`(aciertos + 1) / (muestras + 3)`

Las opciones incluyen coste, tiempo, EV, riesgo y recomendación. Los resultados
reales recalibran a 7, 30 y 90 días.

## 8. Fases

- Fase 0: estructura, guardrails, SQLite y bases.
- Fase 1: Brain, sanitización, DLQ, heartbeat y utilidades.
- Fase 2: ciclo integrado y memoria resumida.
- Fase 3: entregables, sitio, analítica y decisiones.
- Fase 4: Bug Bounty pasivo, scope y borradores locales.
- Fase 5: workflows, doctor, automejora gated y Playwright.
- Fase 6: verificación completa y documentación final.

Cada fase se valida antes de commit. No se hace merge automático a `main`.
