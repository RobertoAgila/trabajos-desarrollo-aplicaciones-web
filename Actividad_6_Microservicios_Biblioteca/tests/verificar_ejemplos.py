"""Pruebas reales HTTP para la nueva carga de datos ficticios (sin tocar el usuario)."""
import json
from contextlib import closing
import os
import socket
import sqlite3
import subprocess
import sys
import tempfile
import time
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from cargar_ejemplos import cargar  # noqa: E402


def puerto_disponible():
    with socket.socket() as sock:
        sock.bind(('127.0.0.1', 0))
        return str(sock.getsockname()[1])


def peticion(base, ruta, metodo='GET', datos=None):
    cuerpo = json.dumps(datos).encode() if datos is not None else None
    url = base + ruta
    solicitud = Request(url, data=cuerpo, method=metodo,
                        headers={'Content-Type': 'application/json'})
    try:
        with urlopen(solicitud, timeout=4) as respuesta:
            return respuesta.status, json.loads(respuesta.read())
    except HTTPError as err:
        return err.code, json.loads(err.read())


def verificar(condicion, descripcion):
    if not condicion:
        raise AssertionError(descripcion)
    print('  OK:', descripcion, flush=True)


def principal():
    cantidad_pruebas = 0
    with tempfile.TemporaryDirectory(prefix='biblioteca_ejemplos_') as carpeta:
        puertos = [puerto_disponible() for _ in range(4)]
        entorno = dict(os.environ)
        entorno['BIBLIOTECA_DATA_DIR'] = carpeta
        entorno.update(dict(zip(['PORT_USUARIOS', 'PORT_LIBROS', 'PORT_PRESTAMOS', 'PORT_FRONTEND'], puertos)))
        modulos = ['servicios.usuarios.app', 'servicios.libros.app',
                   'servicios.prestamos.app', 'frontend.servidor']
        procesos = [subprocess.Popen([sys.executable, '-m', modulo], cwd=ROOT, env=entorno,
                                     stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
                    for modulo in modulos]
        base = 'http://127.0.0.1:' + puertos[-1]
        try:
            for intento in range(90):
                listos = 0
                for puerto in puertos:
                    try:
                        codigo, _ = peticion('http://127.0.0.1:' + puerto, '/health')
                        listos += (codigo == 200)
                    except (URLError, TimeoutError, ConnectionError):
                        pass
                if listos == 4:
                    break
                time.sleep(.15)
            else:
                raise RuntimeError('Los microservicios no iniciaron en los puertos de prueba.')

            # El script debe crear todos los registros A TRAVÉS de la API, no de SQL.
            resumen = cargar(base)
            verificar(resumen == {'usuarios': 6, 'libros': 7, 'prestamos': 6,
                                  'devoluciones': 2}, 'Ejemplos cargados por API HTTP.')
            _, usuarios = peticion(base, '/api/usuarios')
            _, libros = peticion(base, '/api/libros')
            _, prestamos = peticion(base, '/api/prestamos')
            verificar(len(usuarios) == 6, 'Seis usuarios de demostración.')
            verificar(len(libros) == 7, 'Siete libros ficticios.')
            verificar(len(prestamos) == 6, 'Seis préstamos históricos.')
            verificar(sum(p['estado'] == 'activo' for p in prestamos) == 4,
                     'Cuatro préstamos activos.')
            verificar(sum(p['estado'] == 'devuelto' for p in prestamos) == 2,
                     'Dos préstamos devueltos.')
            verificar(sum(l['disponibles'] for l in libros) == 11,
                     'Inventario disponible esperado: 11 ejemplares.')
            agotado = next(l for l in libros if l['titulo'] == 'Arquitectura de Microservicios')
            verificar(agotado['disponibles'] == 0 and agotado['copias_totales'] == 1,
                     'Ejemplo de libro agotado.')
            _, disponibles = peticion(base, '/api/libros/disponibles')
            verificar(all(l['disponibles'] > 0 for l in disponibles) and len(disponibles) == 6,
                     'Lista de disponibles excluye el libro agotado.')
            codigo, _ = peticion(base, '/api/prestamos', 'POST',
                                 {'usuario_id': 999999, 'libro_id': agotado['id']})
            verificar(codigo == 422, 'Usuario inexistente rechazado con HTTP 422.')
            codigo, _ = peticion(base, '/api/prestamos', 'POST',
                                 {'usuario_id': usuarios[0]['id'], 'libro_id': 999999})
            verificar(codigo == 422, 'Libro inexistente rechazado con HTTP 422.')
            codigo, _ = peticion(base, '/api/prestamos', 'POST',
                                 {'usuario_id': usuarios[0]['id'], 'libro_id': agotado['id']})
            verificar(codigo == 409, 'Libro agotado rechazado con HTTP 409.')

            # Prueba de idempotencia: ejecutar la carga dos veces NO duplica registros.
            nuevo = cargar(base)
            verificar(all(valor == 0 for valor in nuevo.values()), 'Segunda carga sin duplicados.')
            _, nuevos_usuarios = peticion(base, '/api/usuarios')
            _, nuevos_libros = peticion(base, '/api/libros')
            _, nuevos_prestamos = peticion(base, '/api/prestamos')
            verificar((len(nuevos_usuarios), len(nuevos_libros), len(nuevos_prestamos)) == (6, 7, 6),
                     'Totales estables tras cargar de nuevo.')

            # El usuario puede seguir realizando operaciones nuevas con la interfaz.
            codigo, usuario = peticion(base, '/api/usuarios', 'POST',
                                        {'nombre': 'Lector de prueba', 'correo': 'lector@example.com'})
            verificar(codigo == 201, 'Permite registrar más usuarios.')
            codigo, libro = peticion(base, '/api/libros', 'POST',
                                      {'titulo': 'Nuevo libro académico', 'autor': 'Autora ficticia',
                                       'copias_totales': 1})
            verificar(codigo == 201, 'Permite registrar más libros.')
            codigo, prestamo = peticion(base, '/api/prestamos', 'POST',
                                        {'usuario_id': usuario['id'], 'libro_id': libro['id']})
            verificar(codigo == 201, 'Préstamo nuevo tras validaciones HTTP.')
            codigo, libro_actual = peticion(base, f"/api/libros/{libro['id']}")
            verificar(codigo == 200 and libro_actual['disponibles'] == 0,
                     'Reserva descuenta una copia del inventario.')
            codigo, devuelto = peticion(base, f"/api/prestamos/{prestamo['id']}/devolver", 'PATCH', {})
            verificar(codigo == 200 and devuelto['estado'] == 'devuelto',
                     'Devolución del préstamo de prueba.')
            codigo, libro_actual = peticion(base, f"/api/libros/{libro['id']}")
            verificar(codigo == 200 and libro_actual['disponibles'] == 1,
                     'Disponibilidad restaurada con la devolución.')

            for nombre in ('usuarios', 'libros', 'prestamos'):
                archivo = Path(carpeta) / (nombre + '.db')
                with closing(sqlite3.connect(archivo)) as db:
                    tablas = [t[0] for t in db.execute(
                        'SELECT name FROM sqlite_master WHERE type="table" AND name NOT LIKE "sqlite_%"')]
                verificar(archivo.exists() and tablas == [nombre],
                         f'BD y tabla separadas del microservicio {nombre}.')
            print('\nRESULTADO: 23 verificaciones adicionales superadas.\n')
        finally:
            for proceso in reversed(procesos):
                if proceso.poll() is None:
                    proceso.terminate()
            for proceso in procesos:
                try:
                    proceso.wait(timeout=4)
                except subprocess.TimeoutExpired:
                    proceso.kill()
                    proceso.wait(timeout=5)


if __name__ == '__main__':
    principal()
