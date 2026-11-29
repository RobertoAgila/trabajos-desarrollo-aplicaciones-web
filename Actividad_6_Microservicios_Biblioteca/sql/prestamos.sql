-- Base de datos EXCLUSIVA del microservicio de Préstamos.
-- Guarda identificadores y datos históricos, pero NO consulta las otras bases por SQL.
CREATE TABLE IF NOT EXISTS prestamos (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  usuario_id INTEGER NOT NULL,
  libro_id INTEGER NOT NULL,
  usuario_nombre TEXT NOT NULL,
  libro_titulo TEXT NOT NULL,
  fecha_prestamo TEXT NOT NULL DEFAULT (datetime('now')),
  fecha_devolucion TEXT,
  estado TEXT NOT NULL DEFAULT 'activo' CHECK (estado IN ('activo', 'devuelto'))
);
