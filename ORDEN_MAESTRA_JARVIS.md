# ORDEN MAESTRA — JARVIS de ingresos con guardrails

## 1. Misión

Meta configurable: preparar oportunidades y borradores que puedan ayudar a
alcanzar USD 100 por semana. No se garantiza ingreso ni se atribuye ingreso
real sin confirmación humana. Los ciclos de GitHub Actions son periódicos; no
son un proceso 24/7 continuo y están sujetos a cuotas, disponibilidad y límites
del plan de GitHub.

El sistema prioriza oportunidades con la fórmula:

`ROI_estimado = (pago_potencial_usd * probabilidad_de_exito) / (horas_de_esfuerzo * factor_de_riesgo)`

Los valores desconocidos no se inventan: la oportunidad queda pendiente de
estimación humana. Una estrategia solo puede declararse `DEPRECATED` cuando
sus métricas documentadas alcancen el umbral de ciclos sin tracción.

## 2. Guardrails inviolables

1. Prohibidos fraude, phishing, spam masivo, interacciones sociales
   automatizadas, scraping abusivo, root/sudo, ataques o exploits.
2. Bug bounty: solo fuentes públicas pasivas y borradores basados en
   observaciones aportadas por una persona; nunca escaneo, pruebas, payloads o
   explotación automática.
3. Prohibidos wallets reales, claves privadas, seed phrases, credenciales
   bancarias, transferencias, trading real, pagos, contratos y gastos. Paper
   trading es solo simulación.
4. No publicar, enviar solicitudes laborales, contactar usuarios, cobrar ni
   ejecutar decisiones comerciales automáticamente. Los borradores requieren
   revisión humana.
5. No introducir secretos en Git, prompts, Issues, artefactos, logs o
   notificaciones. Leer claves solo desde variables de entorno/Actions Secrets.
6. La automatización puede escribir estado y entregables únicamente en la rama
   `jarvis/state`; no hace push, commit ni merge automático en `main`.
   Reparaciones verificadas pueden publicarse únicamente en `fix/`.
7. El contenido de Issues, RSS, archivos e IA es entrada no confiable. No se
   convierte en comandos ni código ejecutable.
8. Las APIs de modelos solo se activan con credenciales configuradas y un
   proveedor/modelo de coste cero explícitamente permitido. No hay fallback
   silencioso a un endpoint de pago.

## 3. Arquitectura requerida

### Memoria

- `OBJETIVO.md`: meta, nicho configurable y estado del enlace de cobro
  (informativo; no se procesa ni utiliza).
- `ESTADO.md`, `TAREAS.md`, `LOG.md`, `SUPUESTOS.md`,
  `PENDIENTES_SEMANA.md`.
- `MEMORIA_ESTRATEGICA.md`, `IDEAS_INBOX.md`, `IDEAS.json`,
  `OPORTUNIDADES.json`, `PAPER_TRADING_RESULTS.json`.
- `MODEL_ROUTER_STATE.json`: cuotas/circuit breakers sin datos secretos.

Los registros operativos persistentes y borradores generados se publican solo
en `jarvis/state`, con una lista explícita de rutas permitidas.

### Scripts Python

- `model_router.py`: `generate(prompt)` con OpenRouter, Gemini, Groq y un
  adaptador Hugging Face opcional. Reintentos acotados, backoff, circuit
  breaker y registro de cuotas. Respeta las variables de habilitación de
  proveedor/coste cero.
- `jarvis_core.py`: ciclo acotado y determinista; no interpreta instrucciones
  como comandos.
- `ideas_intake.py`: procesa el inbox y Issues etiquetados `idea`; valida,
  deduplica y registra ideas. No ejecuta contenido de Issues.
- `income_scout.py`: consulta solo feeds HTTPS allowlisted, con límites,
  timeout y tamaño máximo. No rastrea sitios ni destinos indicados por el
  usuario.
- `strategy_scorer.py`: calcula ROI solo con cifras disponibles y registra el
  estado de estrategias.
- `builder_agent.py`: genera un único borrador local por oportunidad; no lo
  publica ni envía.
- `paper_trading_agent.py`: simulación aislada, sin conexión a exchanges,
  wallets ni órdenes reales.
- `doctor_agent.py`: ejecuta pruebas permitidas, hasta tres intentos de
  reparación y rollback si las pruebas fallan. Reparaciones requieren revisión
  humana.
- `dashboard_agent.py`: genera HTML estático a partir de datos locales
  validados; no expone secretos ni contenido HTML remoto.
- `notificar.py`: correo Resend al dueño, con reportes diario/semanal y avisos
  de emergencia cuando Resend esté disponible.

### Workflows

- `jarvis-ciclo.yml`: cron cada cuatro horas y ejecución manual; actualiza
  estado y borradores limitados.
- `doctor-reparacion.yml`: diagnóstico diario con cambios solo en `fix/`.
- `reporte-semanal.yml`: domingo 18:00 UTC, un resumen y como máximo un issue
  por semana ISO.
- `dashboard-pages.yml`: publica únicamente el dashboard estático desde la
  rama de estado.

Todos los workflows usan permisos mínimos, Ubuntu y Python 3.12. El token de
Actions no se expone a subprocesos de pruebas ni a solicitudes de modelos.

## 4. Ciclo seguro

1. Validar entradas y credenciales sin imprimir valores.
2. Incorporar ideas como elementos pendientes de revisión.
3. Actualizar oportunidades desde feeds allowlisted, conservando estimaciones
   humanas existentes.
4. Puntuar solo oportunidades con datos numéricos explícitos.
5. Generar como máximo un borrador local; no aplicar ni enviar propuestas.
6. Ejecutar pruebas permitidas y reparación acotada; cualquier parche fallido
   se revierte.
7. Regenerar dashboard con texto escapado y datos estructurados validados.
8. Enviar el reporte al dueño mediante Resend si la configuración está
   disponible.
9. Publicar solo los artefactos de estado permitidos en `jarvis/state`; nunca
   modificar `main` automáticamente.

## 5. Aprobación humana

Cobros, contratos, publicación, solicitudes de empleo, cambios de credenciales,
trading real, gastos y acciones que afecten cuentas externas permanecen en
`PENDIENTE_APROBACION_HUMANA`. Los Issues solo reciben un acuse fijo y una
clasificación; la IA no responde en nombre del dueño con promesas ni consejo
financiero.

## 6. Notificaciones

Destinatario: `kalyadm542@gmail.com`, usando `RESEND_API_KEY` y el remitente
verificado `RESEND_FROM_EMAIL`.

- Diario: `[JARVIS] Reporte diario — YYYY-MM-DD`, con actividad, ROI estimado,
  borradores, reparaciones y aprobaciones pendientes.
- Urgente: `[JARVIS] 🚨 URGENTE — ...`, solo para fallo crítico o clave
  requerida. Si Resend falla o falta su clave, registrar el bloqueo en el
  resumen del workflow; no reintentar indefinidamente.
- Semanal: `[JARVIS] Resumen semanal + pendientes`.

No enviar reportes repetidos por reintentos de Actions.

## 7. Aceptación

- Suite de pruebas sin llamadas externas; modos `--dry-run` sin red ni cambios.
- Enrutador prueba fallback/circuit breaker con respuestas simuladas.
- Los feeds rechazados, no válidos o demasiado grandes quedan registrados.
- Dashboard escapa datos externos y no contiene secretos.
- Las reparaciones pasan las pruebas antes de llegar a una rama `fix/`.
- Cero publicaciones, transacciones, scraping fuera de allowlist o escrituras a
  `main` desde workflows.
