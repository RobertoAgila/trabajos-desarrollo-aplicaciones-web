"""Pruebas de integración: usan APIs HTTP reales, una BD temporal por microservicio."""
import json
from contextlib import closing
import os
import sqlite3
import socket
import subprocess
import sys
import tempfile
import time
from pathlib import Path
from urllib.request import Request, urlopen
from urllib.error import HTTPError, URLError

ROOT = Path(__file__).resolve().parents[1]


def puerto_libre():
    with socket.socket() as sock:
        sock.bind(('127.0.0.1', 0))
        return str(sock.getsockname()[1])


def peticion(url, metodo='GET', cuerpo=None):
    datos = json.dumps(cuerpo).encode('utf-8') if cuerpo is not None else None
    req = Request(url, method=metodo, data=datos, headers={'Content-Type': 'application/json'})
    try:
        with urlopen(req, timeout=3) as r:
            bruto = r.read()
            return r.status, json.loads(bruto) if 'application/json' in r.headers.get('Content-Type', '') else bruto
    except HTTPError as exc:
        return exc.code, json.loads(exc.read())


def comprobar(condicion, mensaje):
    if not condicion:
        raise AssertionError(mensaje)
    print('  OK:', mensaje)


def principal():
    with tempfile.TemporaryDirectory(prefix='microservicios_utm_') as carpeta:
        puertos = [puerto_libre() for _ in range(4)]
        entorno = dict(os.environ)
        entorno.update(dict(zip(['PORT_USUARIOS','PORT_LIBROS','PORT_PRESTAMOS','PORT_FRONTEND'], puertos)))
        entorno['BIBLIOTECA_DATA_DIR'] = carpeta
        # Iniciar por separado para cerrar todos los procesos al terminar las pruebas.
        modulos = ['servicios.usuarios.app', 'servicios.libros.app',
                   'servicios.prestamos.app', 'frontend.servidor']
        procesos = [subprocess.Popen([sys.executable, '-m', modulo], cwd=ROOT, env=entorno,
                                     stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
                    for modulo in modulos]
        base = f'http://127.0.0.1:{puertos[3]}'
        try:
            # Esperar a que los CUATRO procesos estén realmente listos.
            for _ in range(70):
                listos = 0
                for puerto in puertos:
                    try:
                        listos += (peticion(f'http://127.0.0.1:{puerto}/health')[0] == 200)
                    except (URLError, TimeoutError):
                        pass
                if listos == 4:
                    break
                time.sleep(.2)
            else:
                raise AssertionError('No pudieron iniciarse los cuatro servicios.')
            for nombre, puerto in zip(['usuarios','libros','prestamos'], puertos[:3]):
                codigo, dato = peticion(f'http://127.0.0.1:{puerto}/health')
                comprobar(codigo == 200 and dato['servicio'] == nombre, f'Servicio {nombre} independiente.')
            codigo, _ = peticion(base + '/')
            comprobar(codigo == 200, 'Frontend servido por HTTP.')
            codigo, usuarios = peticion(base + '/api/usuarios')
            comprobar(codigo == 200 and usuarios == [], 'Consulta inicial de usuarios.')
            codigo, usuario = peticion(base + '/api/usuarios', 'POST', {'nombre':'Ana Torres','correo':'ana@ejemplo.com'})
            comprobar(codigo == 201 and usuario['id'] > 0, 'Registro HTTP de usuario.')
            codigo, _ = peticion(base + '/api/usuarios', 'POST', {'nombre':'Otra Ana','correo':'ana@ejemplo.com'})
            comprobar(codigo == 409, 'No permite correos duplicados.')
            codigo, libro = peticion(base + '/api/libros','POST',{'titulo':'Introducción a Python','autor':'Autor de prueba','copias_totales':1})
            comprobar(codigo == 201 and libro['disponibles'] == 1, 'Registro de libro con inventario independiente.')
            codigo, disponibles = peticion(base + '/api/libros/disponibles')
            comprobar(codigo == 200 and len(disponibles) == 1, 'Consulta exclusiva de libros disponibles.')
            codigo, _ = peticion(base + '/api/prestamos','POST',{'usuario_id':999999,'libro_id':libro['id']})
            comprobar(codigo == 422, 'Rechaza préstamo porque Usuario no existe.')
            codigo, _ = peticion(base + '/api/prestamos','POST',{'usuario_id':usuario['id'],'libro_id':999999})
            comprobar(codigo == 422, 'Rechaza préstamo porque Libro no existe.')
            codigo, prestamo = peticion(base + '/api/prestamos','POST',{'usuario_id':usuario['id'],'libro_id':libro['id']})
            comprobar(codigo == 201 and prestamo['estado'] == 'activo', 'Préstamo registrado tras validar 2 microservicios.')
            codigo, disponibles = peticion(base + '/api/libros/disponibles')
            comprobar(codigo == 200 and disponibles == [], 'Reserva descuenta disponibilidad del libro.')
            codigo, _ = peticion(base + '/api/prestamos','POST',{'usuario_id':usuario['id'],'libro_id':libro['id']})
            comprobar(codigo == 409, 'No permite prestar el mismo ejemplar agotado.')
            codigo, historial = peticion(base + '/api/prestamos')
            comprobar(codigo == 200 and len(historial) == 1, 'Historial almacenado en servicio Préstamos.')
            codigo, devuelto = peticion(base + '/api/prestamos/' + str(prestamo['id']) + '/devolver','PATCH',{})
            comprobar(codigo == 200 and devuelto['estado'] == 'devuelto', 'Devolución actualiza el préstamo.')
            codigo, disponibles = peticion(base + '/api/libros/disponibles')
            comprobar(codigo == 200 and len(disponibles) == 1, 'Devolución restablece disponibilidad por API.')
            codigo, _ = peticion(base + '/api/prestamos/' + str(prestamo['id']) + '/devolver','PATCH',{})
            comprobar(codigo == 409, 'Impide devolución duplicada.')
            for nombre in ['usuarios','libros','prestamos']:
                archivo = Path(carpeta) / (nombre + '.db')
                comprobar(archivo.exists(), f'BD exclusiva {nombre}.db creada.')
                with closing(sqlite3.connect(archivo)) as db:
                    tablas = {r[0] for r in db.execute("SELECT name FROM sqlite_master WHERE type='table'")}
                    comprobar(nombre in tablas, f'Tabla {nombre} presente en BD propia.')
            print('\nRESULTADO FINAL: 24 verificaciones satisfactorias.\n')
        finally:
            for proceso in reversed(procesos):
                if proceso.poll() is None:
                    proceso.terminate()
            for proceso in procesos:
                try:
                    proceso.wait(timeout=5)
                except subprocess.TimeoutExpired:
                    proceso.kill()
                    proceso.wait(timeout=5)


if __name__ == '__main__':
    principal()
