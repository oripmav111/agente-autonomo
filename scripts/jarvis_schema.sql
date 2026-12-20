CREATE TABLE IF NOT EXISTS conversaciones (
    id TEXT PRIMARY KEY,
    ts_inicio TEXT NOT NULL,
    ts_fin TEXT,
    resumen TEXT NOT NULL DEFAULT '',
    contexto_json TEXT NOT NULL DEFAULT '{}'
);
CREATE TABLE IF NOT EXISTS temas (
    id TEXT PRIMARY KEY,
    nombre TEXT NOT NULL UNIQUE,
    estado TEXT NOT NULL DEFAULT 'ACTIVO',
    actualizado TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS tareas (
    id TEXT PRIMARY KEY,
    tema_id TEXT,
    titulo TEXT NOT NULL,
    estado TEXT NOT NULL DEFAULT 'PENDIENTE',
    payload_json TEXT NOT NULL DEFAULT '{}',
    actualizado TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS estrategias (
    id TEXT PRIMARY KEY,
    nombre TEXT NOT NULL,
    estado TEXT NOT NULL,
    metricas_json TEXT NOT NULL DEFAULT '{}',
    actualizado TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS oportunidades (
    id TEXT PRIMARY KEY,
    fuente TEXT NOT NULL,
    titulo TEXT NOT NULL,
    url TEXT NOT NULL DEFAULT '',
    estado TEXT NOT NULL,
    estimaciones_json TEXT NOT NULL DEFAULT '{}',
    actualizado TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS ingresos (
    id TEXT PRIMARY KEY,
    ts TEXT NOT NULL,
    importe REAL NOT NULL,
    moneda TEXT NOT NULL,
    verificado_humano INTEGER NOT NULL DEFAULT 0,
    fuente TEXT NOT NULL DEFAULT ''
);
CREATE TABLE IF NOT EXISTS errores (
    id INTEGER PRIMARY KEY,
    ts TEXT NOT NULL,
    agente TEXT NOT NULL,
    mensaje TEXT NOT NULL,
    resuelto INTEGER NOT NULL DEFAULT 0
);
CREATE TABLE IF NOT EXISTS foros_scan (
    id TEXT PRIMARY KEY,
    ts TEXT NOT NULL,
    fuente TEXT NOT NULL,
    resumen TEXT NOT NULL,
    url TEXT NOT NULL DEFAULT ''
);
CREATE TABLE IF NOT EXISTS novedades (
    id TEXT PRIMARY KEY,
    ts TEXT NOT NULL,
    fuente TEXT NOT NULL,
    titulo TEXT NOT NULL,
    contenido TEXT NOT NULL DEFAULT ''
);
CREATE TABLE IF NOT EXISTS secretos_pedidos (
    nombre TEXT PRIMARY KEY,
    estado TEXT NOT NULL DEFAULT 'FALTANTE',
    actualizado TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS bb_programas (
    id TEXT PRIMARY KEY,
    nombre TEXT NOT NULL,
    scope_publico TEXT NOT NULL DEFAULT '',
    fuente TEXT NOT NULL DEFAULT '',
    revisado_humano INTEGER NOT NULL DEFAULT 0
);
CREATE TABLE IF NOT EXISTS bb_activos (
    id TEXT PRIMARY KEY,
    programa_id TEXT NOT NULL,
    host TEXT NOT NULL,
    fuente_pasiva TEXT NOT NULL,
    observado TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS bb_playbooks (
    id TEXT PRIMARY KEY,
    programa_id TEXT NOT NULL,
    descripcion TEXT NOT NULL,
    requiere_revision INTEGER NOT NULL DEFAULT 1
);
CREATE TABLE IF NOT EXISTS bb_hallazgos (
    id TEXT PRIMARY KEY,
    programa_id TEXT NOT NULL,
    descripcion_humana TEXT NOT NULL,
    estado TEXT NOT NULL DEFAULT 'BORRADOR'
);
CREATE TABLE IF NOT EXISTS bb_logs (
    id INTEGER PRIMARY KEY,
    ts TEXT NOT NULL,
    programa_id TEXT,
    resultado TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS activos_publicados (
    id TEXT PRIMARY KEY,
    tipo TEXT NOT NULL,
    url TEXT NOT NULL DEFAULT '',
    estado TEXT NOT NULL DEFAULT 'PENDIENTE_APROBACION'
);
CREATE TABLE IF NOT EXISTS campanas (
    id TEXT PRIMARY KEY,
    nombre TEXT NOT NULL,
    estado TEXT NOT NULL DEFAULT 'BORRADOR',
    metricas_json TEXT NOT NULL DEFAULT '{}'
);
CREATE TABLE IF NOT EXISTS leads_trabajo (
    id TEXT PRIMARY KEY,
    fuente TEXT NOT NULL,
    contenido TEXT NOT NULL,
    estado TEXT NOT NULL DEFAULT 'BORRADOR'
);
CREATE TABLE IF NOT EXISTS ofertas_cobro (
    id TEXT PRIMARY KEY,
    descripcion TEXT NOT NULL,
    enlace TEXT NOT NULL DEFAULT '',
    estado TEXT NOT NULL DEFAULT 'PENDIENTE_APROBACION'
);
CREATE TABLE IF NOT EXISTS ab_pruebas (
    id TEXT PRIMARY KEY,
    variante_a TEXT NOT NULL,
    variante_b TEXT NOT NULL,
    resultado_json TEXT NOT NULL DEFAULT '{}'
);
CREATE TABLE IF NOT EXISTS perfiles_objetivo (
    id TEXT PRIMARY KEY,
    descripcion_agregada TEXT NOT NULL,
    fuente TEXT NOT NULL,
    consentimiento INTEGER NOT NULL DEFAULT 0
);
CREATE TABLE IF NOT EXISTS automejoras (
    id TEXT PRIMARY KEY,
    propuesta TEXT NOT NULL,
    estado TEXT NOT NULL DEFAULT 'PENDIENTE_REVISION',
    rama TEXT NOT NULL DEFAULT ''
);
CREATE TABLE IF NOT EXISTS fallbacks_log (
    id INTEGER PRIMARY KEY,
    ts TEXT NOT NULL,
    componente TEXT NOT NULL,
    proveedor TEXT NOT NULL DEFAULT '',
    resultado TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS tesoreria (
    id INTEGER PRIMARY KEY,
    ts TEXT NOT NULL,
    ingresos_verificados REAL NOT NULL DEFAULT 0,
    gastos_aprobados REAL NOT NULL DEFAULT 0,
    moneda TEXT NOT NULL DEFAULT 'USD'
);
CREATE TABLE IF NOT EXISTS upgrades_plan (
    id TEXT PRIMARY KEY,
    descripcion TEXT NOT NULL,
    coste_estimado REAL NOT NULL,
    estado TEXT NOT NULL DEFAULT 'PENDIENTE_APROBACION'
);
CREATE TABLE IF NOT EXISTS gastos_aprobados (
    id TEXT PRIMARY KEY,
    descripcion TEXT NOT NULL,
    coste_maximo REAL NOT NULL,
    aprobado_humano INTEGER NOT NULL DEFAULT 0,
    ts_aprobacion TEXT
);
CREATE TABLE IF NOT EXISTS dlq (
    id INTEGER PRIMARY KEY,
    creado TEXT NOT NULL,
    actualizado TEXT NOT NULL,
    tipo TEXT NOT NULL,
    payload_json TEXT NOT NULL,
    intentos INTEGER NOT NULL DEFAULT 0,
    proximo_intento TEXT NOT NULL,
    estado TEXT NOT NULL DEFAULT 'PENDIENTE',
    ultimo_error TEXT NOT NULL DEFAULT ''
);
CREATE TABLE IF NOT EXISTS heartbeats (
    componente TEXT PRIMARY KEY,
    ts TEXT NOT NULL,
    estado TEXT NOT NULL,
    detalles_json TEXT NOT NULL DEFAULT '{}'
);
CREATE TABLE IF NOT EXISTS decisiones (
    id TEXT PRIMARY KEY,
    ts TEXT NOT NULL,
    pregunta TEXT NOT NULL,
    opciones_json TEXT NOT NULL,
    estado TEXT NOT NULL DEFAULT 'PENDIENTE'
);
CREATE TABLE IF NOT EXISTS probabilidades (
    id INTEGER PRIMARY KEY,
    decision_id TEXT NOT NULL,
    opcion_id TEXT NOT NULL,
    aciertos INTEGER NOT NULL DEFAULT 0,
    muestras INTEGER NOT NULL DEFAULT 0,
    p_estimado REAL NOT NULL
);
CREATE TABLE IF NOT EXISTS errores_criticos (
    id INTEGER PRIMARY KEY,
    ts TEXT NOT NULL,
    componente TEXT NOT NULL,
    descripcion TEXT NOT NULL,
    resuelto INTEGER NOT NULL DEFAULT 0
);
CREATE INDEX IF NOT EXISTS idx_tareas_estado ON tareas(estado);
CREATE INDEX IF NOT EXISTS idx_oportunidades_estado ON oportunidades(estado);
CREATE INDEX IF NOT EXISTS idx_dlq_estado_proximo ON dlq(estado, proximo_intento);
CREATE INDEX IF NOT EXISTS idx_decisiones_estado ON decisiones(estado);
