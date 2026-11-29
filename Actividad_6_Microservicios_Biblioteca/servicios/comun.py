"""Utilidades HTTP compartidas. Cada microservicio corre en su PROPIO proceso."""
from http.server import BaseHTTPRequestHandler
from urllib.parse import urlsplit
from urllib.request import Request, urlopen
from urllib.error import HTTPError, URLError
import json
import os
import sqlite3
from pathlib import Path
from contextlib import contextmanager

ROOT = Path(__file__).resolve().parents[1]
DATOS = Path(os.getenv('BIBLIOTECA_DATA_DIR', ROOT / 'datos')).resolve()
DATOS.mkdir(parents=True, exist_ok=True)


@contextmanager
def conexion(nombre_bd):
    """Abre, confirma o revierte, y CIERRA una conexión exclusiva del servicio."""
    db = sqlite3.connect(DATOS / nombre_bd, timeout=10)
    db.row_factory = sqlite3.Row
    db.execute('PRAGMA busy_timeout = 10000')
    db.execute('PRAGMA foreign_keys = ON')
    try:
        yield db
        db.commit()
    except Exception:
        db.rollback()
        raise
    finally:
        db.close()


def crear_esquema(nombre_bd, archivo_sql):
    with conexion(nombre_bd) as db:
        db.executescript((ROOT / 'sql' / archivo_sql).read_text(encoding='utf-8'))


def responder(handler, codigo, datos):
    payload = json.dumps(datos, ensure_ascii=False).encode('utf-8')
    handler.send_response(codigo)
    handler.send_header('Content-Type', 'application/json; charset=utf-8')
    handler.send_header('Content-Length', str(len(payload)))
    handler.send_header('Cache-Control', 'no-store')
    handler.end_headers()
    handler.wfile.write(payload)


def leer_json(handler):
    try:
        tam = int(handler.headers.get('Content-Length', '0'))
        if tam < 1 or tam > 1048576:
            raise ValueError('El cuerpo JSON es obligatorio (máximo 1 MB).')
        valor = json.loads(handler.rfile.read(tam))
        if not isinstance(valor, dict):
            raise ValueError('Se esperaba un objeto JSON.')
        return valor
    except (json.JSONDecodeError, UnicodeDecodeError):
        raise ValueError('El cuerpo no contiene JSON válido.')


def consultar_servicio(url, metodo='GET', datos=None):
    """Comunicación REST real por HTTP entre microservicios (sin bases de datos compartidas)."""
    cuerpo = json.dumps(datos).encode('utf-8') if datos is not None else None
    req = Request(url, data=cuerpo, method=metodo,
                  headers={'Accept': 'application/json', 'Content-Type': 'application/json'})
    try:
        with urlopen(req, timeout=4) as resp:
            return resp.status, json.loads(resp.read().decode('utf-8'))
    except HTTPError as exc:
        try:
            return exc.code, json.loads(exc.read().decode('utf-8'))
        except (json.JSONDecodeError, UnicodeDecodeError):
            return exc.code, {'error': 'El servicio respondió con un error HTTP.'}
    except (URLError, TimeoutError, OSError):
        return 503, {'error': 'Un microservicio requerido no está disponible.'}


class APIHandler(BaseHTTPRequestHandler):
    """Maneja JSON y errores para una API REST de la aplicación."""
    def ruta(self):
        return urlsplit(self.path).path.rstrip('/') or '/'

    def do_GET(self):
        self.responder_ruta('GET')

    def do_POST(self):
        self.responder_ruta('POST')

    def do_PATCH(self):
        self.responder_ruta('PATCH')

    def responder_ruta(self, metodo):
        try:
            self.procesar(metodo, self.ruta())
        except ValueError as err:
            responder(self, 400, {'error': str(err)})
        except sqlite3.IntegrityError:
            responder(self, 409, {'error': 'Conflicto: existe un registro con estos datos.'})
        except Exception:
            # No mostrar trazas ni información privada al cliente.
            import traceback
            traceback.print_exc()
            responder(self, 500, {'error': 'Error interno en el servicio.'})

    def procesar(self, metodo, ruta):
        responder(self, 404, {'error': 'Ruta no encontrada.'})
