-- Base de datos EXCLUSIVA del microservicio de Libros.
CREATE TABLE IF NOT EXISTS libros (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  titulo TEXT NOT NULL,
  autor TEXT NOT NULL,
  copias_totales INTEGER NOT NULL CHECK (copias_totales >= 1),
  disponibles INTEGER NOT NULL CHECK (disponibles >= 0 AND disponibles <= copias_totales),
  creado_en TEXT NOT NULL DEFAULT (datetime('now'))
);
