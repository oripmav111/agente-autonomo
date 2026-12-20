CREATE TABLE IF NOT EXISTS memoria_trabajo (
    clave TEXT PRIMARY KEY,
    valor_json TEXT NOT NULL,
    actualizado TEXT NOT NULL,
    ttl_seconds INTEGER CHECK (ttl_seconds IS NULL OR ttl_seconds >= 0)
);
CREATE TABLE IF NOT EXISTS memoria_episodica (
    id INTEGER PRIMARY KEY,
    ts TEXT NOT NULL,
    agente TEXT NOT NULL,
    tipo TEXT NOT NULL CHECK (
        tipo IN ('accion', 'observacion', 'error', 'decision', 'resultado', 'ingreso')
    ),
    contenido TEXT NOT NULL,
    contexto_json TEXT NOT NULL DEFAULT '{}',
    importancia REAL NOT NULL DEFAULT 1.0 CHECK (importancia >= 0 AND importancia <= 10),
    tags TEXT NOT NULL DEFAULT '',
    tema_id TEXT,
    tarea_id TEXT,
    expire_at TEXT
);
CREATE VIRTUAL TABLE IF NOT EXISTS memoria_fts USING fts5(
    contenido,
    tags,
    agente,
    tipo,
    content='memoria_episodica',
    content_rowid='id',
    tokenize='unicode61'
);
CREATE TRIGGER IF NOT EXISTS memoria_episodica_ai
AFTER INSERT ON memoria_episodica BEGIN
    INSERT INTO memoria_fts(rowid, contenido, tags, agente, tipo)
    VALUES (new.id, new.contenido, new.tags, new.agente, new.tipo);
END;
CREATE TRIGGER IF NOT EXISTS memoria_episodica_ad
AFTER DELETE ON memoria_episodica BEGIN
    INSERT INTO memoria_fts(memoria_fts, rowid, contenido, tags, agente, tipo)
    VALUES ('delete', old.id, old.contenido, old.tags, old.agente, old.tipo);
END;
CREATE TRIGGER IF NOT EXISTS memoria_episodica_au
AFTER UPDATE ON memoria_episodica BEGIN
    INSERT INTO memoria_fts(memoria_fts, rowid, contenido, tags, agente, tipo)
    VALUES ('delete', old.id, old.contenido, old.tags, old.agente, old.tipo);
    INSERT INTO memoria_fts(rowid, contenido, tags, agente, tipo)
    VALUES (new.id, new.contenido, new.tags, new.agente, new.tipo);
END;
CREATE TABLE IF NOT EXISTS memoria_semantica (
    id INTEGER PRIMARY KEY,
    ts TEXT NOT NULL,
    entidad TEXT NOT NULL,
    atributo TEXT NOT NULL,
    valor TEXT NOT NULL,
    confianza REAL NOT NULL DEFAULT 0.5 CHECK (confianza >= 0 AND confianza <= 1),
    fuente TEXT NOT NULL DEFAULT '',
    actualizado TEXT NOT NULL,
    UNIQUE(entidad, atributo)
);
CREATE TABLE IF NOT EXISTS memoria_procedural (
    id INTEGER PRIMARY KEY,
    nombre TEXT NOT NULL UNIQUE,
    pasos_json TEXT NOT NULL,
    exito_count INTEGER NOT NULL DEFAULT 0,
    fallo_count INTEGER NOT NULL DEFAULT 0,
    ultima_ejecucion TEXT,
    notas TEXT NOT NULL DEFAULT ''
);
CREATE TABLE IF NOT EXISTS memoria_consolidacion (
    id INTEGER PRIMARY KEY,
    ts TEXT NOT NULL,
    periodo TEXT NOT NULL,
    entradas_procesadas INTEGER NOT NULL,
    resumen TEXT NOT NULL,
    insights_json TEXT NOT NULL DEFAULT '[]'
);
CREATE INDEX IF NOT EXISTS idx_memoria_episodica_ts ON memoria_episodica(ts);
CREATE INDEX IF NOT EXISTS idx_memoria_episodica_expire ON memoria_episodica(expire_at);
CREATE INDEX IF NOT EXISTS idx_memoria_semantica_entidad ON memoria_semantica(entidad);
