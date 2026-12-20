# Tareas

Añade tareas pendientes solo con uno de estos identificadores exactos:

- `run-tests`: ejecuta `python -m unittest discover -s tests`.
- `check-syntax`: compila los scripts Python usando una caché temporal.

Formato permitido: `- [ ] run-tests` o `- [ ] check-syntax`. No se aceptan
comandos, argumentos ni texto adicional. El agente marca la tarea como
completada (`[x]`) cuando termina correctamente.
