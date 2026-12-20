# Supuestos

- Se usará `prime-intellect/intellect-4:free`; el sufijo `:free` evita elegir un modelo OpenRouter de pago. No habrá fallback de pago.
- Se permiten hasta tres intentos de parche por tarea fallida; cada parche debe pasar la comprobación correspondiente y un fallo revierte sus cambios.
- Las reparaciones aprobadas se publican solo en ramas `fix/` desde GitHub Actions y nunca se mezclan automáticamente en `main`.
- Los reportes semanales se identifican por semana ISO para evitar issues y correos duplicados en reintentos.
- El generador de contenido produce un único borrador por solicitud; no publica ni interactúa con plataformas.
- El workflow semanal requiere `issues: write` para el issue semanal y `contents: write` para persistir estado allowlisted; el ciclo y doctor requieren `contents: write` para ramas `fix/` y `jarvis/state`.
- `RESEND_FROM_EMAIL` se configura como variable de repositorio y debe ser un remitente verificado en Resend.
- El correo de bienvenida solo se envía al activar explícitamente `send_welcome` en una ejecución manual.
- El nicho inicial se limita a oportunidades remotas de software/automatización; la meta de USD 100 semanales es un objetivo, no una promesa de ingresos.
- Tras el umbral de 42 ciclos sin tracción, se elige la alternativa con mayor ROI puntuada; si no hay una, el sistema cambia a borradores de ideas digitales sin afirmar demanda ni ingresos.
- El cron de cuatro horas no equivale a un proceso continuo 24/7 y puede retrasarse por límites o disponibilidad de GitHub Actions.
- Solo se consultarán feeds oficiales allowlisted. Remotive, We Work Remotely y Hacker News RSS están disponibles; `remoteok.com/remote-jobs.rss` devolvió HTTP 410 y el feed de HackerOne probado devolvió HTTP 404. No se harán scraping ni scans para reemplazarlos.
- GitHub Jobs está descontinuado. Product Hunt requiere una aplicación OAuth; queda fuera del ciclo automático hasta disponer de una API gratuita verificable.
- La documentación actual de Hugging Face indica que las cuentas Free no reciben créditos de Inference Providers. Su adaptador queda deshabilitado salvo autorización humana explícita; no es fallback de coste cero.
- Los modelos de Gemini/Groq y sus condiciones gratuitas dependen de disponibilidad y cuenta. Sus fallbacks requieren habilitación explícita del dueño; OpenRouter solo usa un ID terminado en `:free`.
- No se automatizan aplicaciones a empleos, contacto con empresas, publicaciones ni cobros. Las ideas producen registros/borradores, no acciones externas.
- El estado de ciclo se guarda solo en `jarvis/state`; las ediciones fuente permanecen en `main` y requieren revisión humana.
