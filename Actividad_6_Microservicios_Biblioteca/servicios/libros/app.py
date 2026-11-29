"""Microservicio 2: libros, disponibilidad y reservas atómicas (puerto 5002)."""
from http.server import ThreadingHTTPServer
import os
import re
from servicios.comun import APIHandler, conexion, crear_esquema, leer_json, responder

BD = 'libros.db'


class Handler(APIHandler):
    def procesar(self, metodo, ruta):
        if metodo == 'GET' and ruta == '/health':
            return responder(self, 200, {'servicio': 'libros', 'estado': 'ok'})
        if metodo == 'GET' and ruta in ('/libros', '/libros/disponibles'):
            condicion = ' WHERE disponibles > 0' if ruta.endswith('/disponibles') else ''
            with conexion(BD) as db:
                libros = [dict(r) for r in db.execute('SELECT * FROM libros' + condicion + ' ORDER BY id DESC')]
            return responder(self, 200, libros)
        if metodo == 'GET' and re.fullmatch(r'/libros/\d+', ruta):
            identificador = int(ruta.rsplit('/', 1)[-1])
            with conexion(BD) as db:
                libro = db.execute('SELECT * FROM libros WHERE id=?', (identificador,)).fetchone()
            return responder(self, 200, dict(libro)) if libro else responder(self, 404, {'error': 'Libro no encontrado.'})
        if metodo == 'POST' and ruta == '/libros':
            datos = leer_json(self)
            titulo = str(datos.get('titulo') or '').strip()
            autor = str(datos.get('autor') or '').strip()
            if not 2 <= len(titulo) <= 180 or not 2 <= len(autor) <= 120:
                raise ValueError('Título y autor deben tener al menos 2 caracteres.')
            try:
                cantidad = int(datos.get('copias_totales', 1))
            except (TypeError, ValueError):
                raise ValueError('La cantidad debe ser un número entero.')
            if not 1 <= cantidad <= 999:
                raise ValueError('Las copias deben estar entre 1 y 999.')
            with conexion(BD) as db:
                cursor = db.execute('INSERT INTO libros(titulo,autor,copias_totales,disponibles) VALUES (?,?,?,?)',
                                    (titulo, autor, cantidad, cantidad))
                libro = db.execute('SELECT * FROM libros WHERE id=?', (cursor.lastrowid,)).fetchone()
                db.commit()
            return responder(self, 201, dict(libro))
        # Estos endpoints son invocados POR EL MICROSERVICIO DE PRÉSTAMOS vía HTTP.
        if metodo == 'POST' and re.fullmatch(r'/libros/\d+/(reservar|liberar)', ruta):
            piezas = ruta.split('/')
            identificador, accion = int(piezas[2]), piezas[3]
            with conexion(BD) as db:
                db.execute('BEGIN IMMEDIATE')
                if accion == 'reservar':
                    cambio = db.execute('UPDATE libros SET disponibles=disponibles-1 WHERE id=? AND disponibles>0',
                                        (identificador,))
                    mensaje = 'No hay ejemplares disponibles o el libro no existe.'
                else:
                    cambio = db.execute('UPDATE libros SET disponibles=disponibles+1 WHERE id=? AND disponibles<copias_totales',
                                        (identificador,))
                    mensaje = 'No es posible liberar este ejemplar.'
                if cambio.rowcount == 0:
                    db.rollback()
                    return responder(self, 409, {'error': mensaje})
                libro = db.execute('SELECT * FROM libros WHERE id=?', (identificador,)).fetchone()
                db.commit()
            return responder(self, 200, dict(libro))
        return responder(self, 404, {'error': 'Endpoint no encontrado en Libros.'})


def main():
    crear_esquema(BD, 'libros.sql')
    puerto = int(os.getenv('PORT_LIBROS', '5002'))
    print(f'[LIBROS] http://127.0.0.1:{puerto}', flush=True)
    ThreadingHTTPServer(('127.0.0.1', puerto), Handler).serve_forever()


if __name__ == '__main__':
    main()
