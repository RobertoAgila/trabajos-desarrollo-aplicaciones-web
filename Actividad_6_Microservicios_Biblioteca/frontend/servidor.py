"""Servidor de interfaz web y puerta de enlace (API Gateway), puerto 5000."""
from http.server import ThreadingHTTPServer, BaseHTTPRequestHandler
from urllib.parse import urlsplit
from pathlib import Path
from servicios.comun import consultar_servicio, responder
import os

ARCHIVOS = Path(__file__).parent
RUTAS = {'usuarios': 'PORT_USUARIOS', 'libros': 'PORT_LIBROS', 'prestamos': 'PORT_PRESTAMOS'}
PREDETERMINADOS = {'usuarios': '5001', 'libros': '5002', 'prestamos': '5003'}


class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        self.procesar('GET')

    def do_POST(self):
        self.procesar('POST')

    def do_PATCH(self):
        self.procesar('PATCH')

    def procesar(self, metodo):
        ruta = urlsplit(self.path).path
        if metodo == 'GET' and ruta in ('/', '/index.html', '/estilos.css', '/aplicacion.js'):
            nombre = 'index.html' if ruta == '/' else ruta.lstrip('/')
            archivo = ARCHIVOS / nombre
            contenido = archivo.read_bytes()
            mime = 'text/html' if nombre.endswith('.html') else ('text/css' if nombre.endswith('.css') else 'application/javascript')
            self.send_response(200)
            self.send_header('Content-Type', mime + '; charset=utf-8')
            self.send_header('Content-Length', str(len(contenido)))
            self.send_header('Cache-Control', 'no-cache')
            self.end_headers()
            self.wfile.write(contenido)
            return
        if metodo == 'GET' and ruta == '/health':
            return responder(self, 200, {'servicio': 'frontend', 'estado': 'ok'})
        if ruta.startswith('/api/'):
            partes = ruta.split('/')
            servicio = partes[2] if len(partes) > 2 else ''
            if servicio not in RUTAS:
                return responder(self, 404, {'error': 'Servicio desconocido.'})
            # API Gateway: los clientes acceden a un único puerto, sin conectarse a las BD.
            puerto = os.getenv(RUTAS[servicio], PREDETERMINADOS[servicio])
            destino = f'http://127.0.0.1:{puerto}' + ruta[4:]
            cuerpo = None
            if metodo in ('POST', 'PATCH'):
                try:
                    longitud = int(self.headers.get('Content-Length', 0))
                    if longitud > 1048576:
                        return responder(self, 413, {'error': 'Contenido demasiado grande.'})
                    import json
                    cuerpo = json.loads(self.rfile.read(longitud)) if longitud else {}
                except (ValueError, UnicodeDecodeError):
                    return responder(self, 400, {'error': 'JSON inválido.'})
            codigo, resultado = consultar_servicio(destino, metodo, cuerpo)
            return responder(self, codigo, resultado)
        return responder(self, 404, {'error': 'Ruta no encontrada.'})


def main():
    puerto = int(os.getenv('PORT_FRONTEND', '5000'))
    print(f'[FRONTEND] http://127.0.0.1:{puerto}', flush=True)
    ThreadingHTTPServer(('127.0.0.1', puerto), Handler).serve_forever()


if __name__ == '__main__':
    main()
