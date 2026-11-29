"""Microservicio 1: registro y consulta de usuarios (puerto 5001)."""
from http.server import ThreadingHTTPServer
import os
import re
from servicios.comun import APIHandler, conexion, crear_esquema, leer_json, responder

BD = 'usuarios.db'


class Handler(APIHandler):
    def procesar(self, metodo, ruta):
        if metodo == 'GET' and ruta == '/health':
            return responder(self, 200, {'servicio': 'usuarios', 'estado': 'ok'})
        if metodo == 'GET' and ruta == '/usuarios':
            with conexion(BD) as db:
                usuarios = [dict(r) for r in db.execute('SELECT * FROM usuarios ORDER BY id DESC')]
            return responder(self, 200, usuarios)
        if metodo == 'GET' and re.fullmatch(r'/usuarios/\d+', ruta):
            identificador = int(ruta.rsplit('/', 1)[-1])
            with conexion(BD) as db:
                usuario = db.execute('SELECT * FROM usuarios WHERE id=?', (identificador,)).fetchone()
            return responder(self, 200, dict(usuario)) if usuario else responder(self, 404, {'error': 'Usuario no encontrado.'})
        if metodo == 'POST' and ruta == '/usuarios':
            datos = leer_json(self)
            nombre = str(datos.get('nombre') or '').strip()
            correo = str(datos.get('correo') or '').strip().lower()
            if not 2 <= len(nombre) <= 100:
                raise ValueError('El nombre debe tener entre 2 y 100 caracteres.')
            if not re.fullmatch(r'[^\s@]+@[^\s@]+\.[^\s@]+', correo) or len(correo) > 160:
                raise ValueError('Ingrese un correo electrónico válido.')
            with conexion(BD) as db:
                cursor = db.execute('INSERT INTO usuarios(nombre,correo) VALUES (?,?)', (nombre, correo))
                fila = db.execute('SELECT * FROM usuarios WHERE id=?', (cursor.lastrowid,)).fetchone()
                db.commit()
            return responder(self, 201, dict(fila))
        return responder(self, 404, {'error': 'Endpoint no encontrado en Usuarios.'})


def main():
    crear_esquema(BD, 'usuarios.sql')
    puerto = int(os.getenv('PORT_USUARIOS', '5001'))
    print(f'[USUARIOS] http://127.0.0.1:{puerto}', flush=True)
    ThreadingHTTPServer(('127.0.0.1', puerto), Handler).serve_forever()


if __name__ == '__main__':
    main()
