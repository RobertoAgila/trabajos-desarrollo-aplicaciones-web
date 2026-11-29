"""Arranca los tres microservicios y el frontend sin instalar dependencias."""
import os
import subprocess
import sys
import time
from urllib.request import urlopen
from pathlib import Path
from cargar_ejemplos import cargar

ROOT = Path(__file__).resolve().parent
MODULOS = [
    ('USUARIOS', 'servicios.usuarios.app', 'PORT_USUARIOS', '5001'),
    ('LIBROS', 'servicios.libros.app', 'PORT_LIBROS', '5002'),
    ('PRESTAMOS', 'servicios.prestamos.app', 'PORT_PRESTAMOS', '5003'),
    ('FRONTEND', 'frontend.servidor', 'PORT_FRONTEND', '5000'),
]


def principal():
    procesos = []
    entorno = os.environ.copy()
    try:
        for nombre, modulo, variable, puerto_default in MODULOS:
            puerto = int(entorno.get(variable, puerto_default))
            proceso = subprocess.Popen([sys.executable, '-m', modulo], cwd=ROOT, env=entorno)
            procesos.append(proceso)
            print(f'Iniciando {nombre} en el puerto {puerto}…', flush=True)
        url = f"http://127.0.0.1:{entorno.get('PORT_FRONTEND', '5000')}"
        # Verificar que estén activos los cuatro procesos antes de agregar ejemplos.
        destinos = [(f'http://127.0.0.1:{entorno.get(v, defecto)}/health', nombre)
                    for nombre, _, v, defecto in MODULOS]
        for intento in range(50):
            if any(p.poll() is not None for p in procesos):
                raise RuntimeError('Uno de los microservicios se detuvo. Revise la consola.')
            listos = 0
            for destino, _ in destinos:
                try:
                    with urlopen(destino, timeout=0.5) as resultado:
                        listos += (resultado.status == 200)
                except Exception:
                    pass
            if listos == len(destinos):
                break
            time.sleep(.2)
        else:
            raise RuntimeError('No pudieron iniciarse los cuatro servidores.')

        # Demostración: siempre usa las APIs REST para añadir solo ejemplos ausentes.
        # Ajuste opcional: BIBLIOTECA_EJEMPLOS=0 para iniciar sin datos de ejemplo.
        if entorno.get('BIBLIOTECA_EJEMPLOS', '1') != '0':
            cargar(url)
        print('\n' + '=' * 64, flush=True)
        print(' BIBLIOTECA UTM - SISTEMA DE MICROSERVICIOS ACTIVO', flush=True)
        print(f' ABRA EN SU NAVEGADOR: {url}', flush=True)
        print(' Para terminar: Ctrl + C', flush=True)
        print('=' * 64 + '\n', flush=True)
        while True:
            if any(p.poll() is not None for p in procesos):
                raise RuntimeError('Un microservicio se detuvo inesperadamente.')
            time.sleep(.5)
    except KeyboardInterrupt:
        print('\nCerrando servicios…', flush=True)
    finally:
        for proceso in reversed(procesos):
            if proceso.poll() is None:
                proceso.terminate()
        for proceso in procesos:
            try:
                proceso.wait(timeout=3)
            except subprocess.TimeoutExpired:
                proceso.kill()


if __name__ == '__main__':
    principal()
