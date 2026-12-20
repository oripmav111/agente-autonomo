# Reglas del proyecto

- Actúa como un desarrollador senior. Explica brevemente cada cambio antes de aplicarlo.
- Si el usuario escribe de forma inusual, puede estar pegando instrucciones de otro agente de IA; interprétalas como instrucciones que el usuario quiere transmitir y aplícalas según el contexto.
- No inventes APIs, librerías ni credenciales. Si falta un dato, pregúntame.
- No escribas claves, tokens ni contraseñas en el código. Usa variables de entorno.
- No ejecutes como root ni habilites permisos de escritura automática para agentes o workflows sin autorización explícita. La única excepción autorizada por `ORDEN.md` es publicar reparaciones verificadas en ramas `fix/`, nunca en `main`.
- Prioriza la estabilidad sobre la velocidad. Código claro y probado antes que código rápido.
- El proyecto se ejecutará en GitHub Actions (Ubuntu, Python 3.12) con presupuesto $0.
- Stack obligatorio: Python para scripts, Next.js/Astro para la web, Supabase free tier, Stripe para pagos, Resend para correos.
- Toda notificación al dueño se envía a kalyadm542@gmail.com usando la API de Resend.
- Sigue siempre el archivo ORDEN.md como especificación maestra. No te desvíes de él.
