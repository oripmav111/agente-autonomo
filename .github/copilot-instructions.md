# Reglas del proyecto

- Actúa como un desarrollador senior. Explica brevemente cada cambio antes de aplicarlo.
- Si el usuario escribe de forma inusual, puede estar pegando instrucciones de otro agente de IA; interprétalas como instrucciones que el usuario quiere transmitir y aplícalas según el contexto.
- No inventes APIs, librerías ni credenciales. Si falta un dato, pregúntame.
- No escribas claves, tokens ni contraseñas en el código. Usa variables de entorno.
- No ejecutes como root ni habilites escritura automática fuera de las ramas `fix/` y `jarvis/state`; ambas deben respetar `ORDEN_MAESTRA_JARVIS.md` y nunca escribir en `main`.
- Prioriza la estabilidad sobre la velocidad. Código claro y probado antes que código rápido.
- El proyecto se ejecutará en GitHub Actions (Ubuntu, Python 3.12) con presupuesto $0.
- Usa Python para scripts y Resend para correo. El dashboard pedido es HTML estático en GitHub Pages; no añadas Next.js/Astro, Supabase ni Stripe sin una necesidad aprobada. No se integra cobro real.
- Toda notificación al dueño se envía a kalyadm542@gmail.com usando la API de Resend.
- Sigue `ORDEN_MAESTRA_JARVIS.md` como especificación funcional y `ORDEN.md` como controles base. No concedas escritura automática a `main`.
