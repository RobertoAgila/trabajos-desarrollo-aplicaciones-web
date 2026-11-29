"""Microservicio 3: valida Usuario y Libro POR HTTP antes de registrar préstamos."""
from http.server import ThreadingHTTPServer
import os
import re
from servicios.comun import APIHandler, conexion, crear_esquema, consultar_servicio, leer_json, responder

BD = 'prestamos.db'
URL_USUARIOS = lambda: f"http://127.0.0.1:{os.getenv('PORT_USUARIOS', '5001')}"
URL_LIBROS = lambda: f"http://127.0.0.1:{os.getenv('PORT_LIBROS', '5002')}"


class Handler(APIHandler):
    def procesar(self, metodo, ruta):
        if metodo == 'GET' and ruta == '/health':
            return responder(self, 200, {'servicio': 'prestamos', 'estado': 'ok'})
        if metodo == 'GET' and ruta == '/prestamos':
            with conexion(BD) as db:
                filas = [dict(r) for r in db.execute('SELECT * FROM prestamos ORDER BY id DESC')]
            return responder(self, 200, filas)
        if metodo == 'POST' and ruta == '/prestamos':
            datos = leer_json(self)
            try:
                usuario_id = int(datos.get('usuario_id', 0))
                libro_id = int(datos.get('libro_id', 0))
            except (ValueError, TypeError):
                raise ValueError('Identificadores de usuario y libro inválidos.')
            if usuario_id < 1 or libro_id < 1:
                raise ValueError('Seleccione un usuario y un libro válidos.')
            # Validación 1: el microservicio de Usuarios confirma la existencia.
            cod_usuario, usuario = consultar_servicio(f'{URL_USUARIOS()}/usuarios/{usuario_id}')
            if cod_usuario == 503:
                return responder(self, 503, usuario)
            if cod_usuario != 200:
                return responder(self, 422, {'error': 'No se puede prestar: el usuario no existe.'})
            # Validación 2: el microservicio de Libros confirma disponibilidad.
            cod_libro, libro = consultar_servicio(f'{URL_LIBROS()}/libros/{libro_id}')
            if cod_libro == 503:
                return responder(self, 503, libro)
            if cod_libro != 200:
                return responder(self, 422, {'error': 'No se puede prestar: el libro no existe.'})
            if libro['disponibles'] < 1:
                return responder(self, 409, {'error': 'No hay ejemplares disponibles de este libro.'})
            # La reserva es ATÓMICA en la base de Libros y evita prestar la última copia dos veces.
            cod_reserva, reserva = consultar_servicio(f'{URL_LIBROS()}/libros/{libro_id}/reservar', 'POST', {})
            if cod_reserva != 200:
                return responder(self, cod_reserva, reserva)
            try:
                with conexion(BD) as db:
                    cursor = db.execute('INSERT INTO prestamos(usuario_id,libro_id,usuario_nombre,libro_titulo) VALUES (?,?,?,?)',
                                        (usuario_id, libro_id, usuario['nombre'], libro['titulo']))
                    fila = db.execute('SELECT * FROM prestamos WHERE id=?', (cursor.lastrowid,)).fetchone()
                    db.commit()
            except Exception:
                # Compensación: si no se guarda el préstamo, devolver la copia reservada.
                consultar_servicio(f'{URL_LIBROS()}/libros/{libro_id}/liberar', 'POST', {})
                raise
            return responder(self, 201, dict(fila))
        if metodo == 'PATCH' and re.fullmatch(r'/prestamos/\d+/devolver', ruta):
            identificador = int(ruta.split('/')[2])
            with conexion(BD) as db:
                db.execute('BEGIN IMMEDIATE')
                prestamo = db.execute('SELECT * FROM prestamos WHERE id=?', (identificador,)).fetchone()
                if not prestamo:
                    db.rollback()
                    return responder(self, 404, {'error': 'Préstamo no encontrado.'})
                if prestamo['estado'] == 'devuelto':
                    db.rollback()
                    return responder(self, 409, {'error': 'El libro ya fue devuelto.'})
                # Devuelve el ejemplar al servicio de Libros por HTTP; sin acceder a su BD.
                cod, resultado = consultar_servicio(f"{URL_LIBROS()}/libros/{prestamo['libro_id']}/liberar", 'POST', {})
                if cod != 200:
                    db.rollback()
                    return responder(self, 503, {'error': 'No fue posible actualizar la disponibilidad del libro.'})
                db.execute("UPDATE prestamos SET estado='devuelto',fecha_devolucion=datetime('now') WHERE id=?", (identificador,))
                fila = db.execute('SELECT * FROM prestamos WHERE id=?', (identificador,)).fetchone()
                db.commit()
            return responder(self, 200, dict(fila))
        return responder(self, 404, {'error': 'Endpoint no encontrado en Préstamos.'})


def main():
    crear_esquema(BD, 'prestamos.sql')
    puerto = int(os.getenv('PORT_PRESTAMOS', '5003'))
    print(f'[PRESTAMOS] http://127.0.0.1:{puerto}', flush=True)
    ThreadingHTTPServer(('127.0.0.1', puerto), Handler).serve_forever()


if __name__ == '__main__':
    main()
