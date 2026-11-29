"""Carga datos académicos FICTICIOS mediante APIs REST, nunca por SQL cruzado.

Es idempotente: identifica usuarios por email, libros por título+autor y préstamos
por la pareja usuario/libro. Se puede ejecutar al inicio o manualmente.
"""
import argparse
import json
import os
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

# Nombres, correos, títulos y autores inventados únicamente para demostración.
USUARIOS = [
    ('Ana Torres', 'ana.torres@example.com'),
    ('Luis Mendoza', 'luis.mendoza@example.com'),
    ('María Cedeño', 'maria.cedeno@example.com'),
    ('Carlos Mero', 'carlos.mero@example.com'),
    ('Sofía Zambrano', 'sofia.zambrano@example.com'),
    ('Daniel Vera', 'daniel.vera@example.com'),
]

LIBROS = [
    ('Fundamentos de Python', 'Elena Vivas', 2),
    ('Desarrollo de Aplicaciones Web', 'Pedro Loor', 3),
    ('Arquitectura de Microservicios', 'Verónica Mendoza', 1),
    ('Bases de Datos Relacionales', 'Jorge Salazar', 2),
    ('Introducción a Redes', 'Carmen Peña', 2),
    ('APIs REST con JavaScript', 'David Vera', 3),
    ('Seguridad Informática Básica', 'Lorena Mena', 2),
]

# (correo de ejemplo, título del libro, devuelto)
PRESTAMOS = [
    ('ana.torres@example.com', 'Fundamentos de Python', False),
    ('luis.mendoza@example.com', 'Desarrollo de Aplicaciones Web', False),
    ('maria.cedeno@example.com', 'Arquitectura de Microservicios', False),
    ('daniel.vera@example.com', 'Introducción a Redes', False),
    ('carlos.mero@example.com', 'Bases de Datos Relacionales', True),
    ('sofia.zambrano@example.com', 'APIs REST con JavaScript', True),
]


def pedir(base, ruta, metodo='GET', datos=None):
    """Consulta el gateway HTTP igual que el navegador; respeta las validaciones."""
    cuerpo = json.dumps(datos, ensure_ascii=False).encode('utf-8') if datos is not None else None
    solicitud = Request(base.rstrip('/') + '/api' + ruta, data=cuerpo, method=metodo,
                        headers={'Content-Type': 'application/json', 'Accept': 'application/json'})
    try:
        with urlopen(solicitud, timeout=8) as respuesta:
            return respuesta.status, json.loads(respuesta.read().decode('utf-8'))
    except HTTPError as error:
        try:
            mensaje = json.loads(error.read().decode('utf-8'))
        except (ValueError, UnicodeError):
            mensaje = {'error': 'Respuesta HTTP inesperada'}
        raise RuntimeError(f'{metodo} {ruta}: HTTP {error.code}: {mensaje.get("error", mensaje)}') from error
    except (URLError, TimeoutError) as error:
        raise RuntimeError('Los microservicios todavía no están disponibles.') from error


def cargar(base, informar=print):
    """Agrega únicamente los registros ficticios que todavía no existan."""
    _, usuarios = pedir(base, '/usuarios')
    _, libros = pedir(base, '/libros')
    _, prestamos = pedir(base, '/prestamos')
    mapa_usuarios = {u['correo'].lower(): u for u in usuarios}
    mapa_libros = {(l['titulo'].casefold(), l['autor'].casefold()): l for l in libros}
    pares_prestados = {(p['usuario_id'], p['libro_id']) for p in prestamos}
    n_usuarios = n_libros = n_prestamos = n_devoluciones = 0

    # Servicio 01: las altas se realizan vía POST /api/usuarios.
    for nombre, correo in USUARIOS:
        if correo not in mapa_usuarios:
            _, usuario = pedir(base, '/usuarios', 'POST', {'nombre': nombre, 'correo': correo})
            mapa_usuarios[correo] = usuario
            n_usuarios += 1

    # Servicio 02: cada libro se crea con sus copias iniciales, vía HTTP.
    for titulo, autor, cantidad in LIBROS:
        clave = (titulo.casefold(), autor.casefold())
        if clave not in mapa_libros:
            _, libro = pedir(base, '/libros', 'POST', {
                'titulo': titulo, 'autor': autor, 'copias_totales': cantidad
            })
            mapa_libros[clave] = libro
            n_libros += 1

    # Servicio 03: valida contra Usuarios y Libros ANTES de registrar.
    # Las devoluciones se realizan con la API PATCH, nunca alterando otra BD.
    for correo, titulo, devolver in PRESTAMOS:
        usuario = mapa_usuarios[correo]
        libro = next(l for (t, _), l in mapa_libros.items() if t == titulo.casefold())
        clave = (usuario['id'], libro['id'])
        if clave not in pares_prestados:
            _, prestamo = pedir(base, '/prestamos', 'POST', {
                'usuario_id': usuario['id'], 'libro_id': libro['id']
            })
            pares_prestados.add(clave)
            n_prestamos += 1
            if devolver:
                pedir(base, f"/prestamos/{prestamo['id']}/devolver", 'PATCH', {})
                n_devoluciones += 1
    informar(f'[EJEMPLOS] Nuevos: {n_usuarios} usuarios, {n_libros} libros, '
             f'{n_prestamos} préstamos y {n_devoluciones} devoluciones.')
    informar('[EJEMPLOS] Datos ficticios disponibles en la interfaz web.')
    return dict(usuarios=n_usuarios, libros=n_libros,
                prestamos=n_prestamos, devoluciones=n_devoluciones)


def principal():
    analizador = argparse.ArgumentParser(description='Carga de ejemplos académicos por HTTP (idempotente)')
    analizador.add_argument('--url', default=f"http://127.0.0.1:{os.getenv('PORT_FRONTEND', '5000')}")
    argumentos = analizador.parse_args()
    cargar(argumentos.url)


if __name__ == '__main__':
    principal()
