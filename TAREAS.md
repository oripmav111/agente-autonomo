# Tareas

Añade tareas pendientes solo con uno de estos identificadores exactos:

- `run-tests`: ejecuta `python -m unittest discover -s tests`.
- `check-syntax`: compila los scripts Python usando una caché temporal.
- `review-ideas`: incorpora ideas del inbox/Issues como pendientes para revisión.

Formato permitido: `- [ ] run-tests`, `- [ ] check-syntax` o
`- [ ] review-ideas`. No se aceptan comandos, argumentos ni texto adicional.
Para `review-ideas`, el contenido de una idea nunca se interpreta como comando
y las ideas sensibles se bloquean. El agente marca la tarea como completada
(`[x]`) cuando termina correctamente.
