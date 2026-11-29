# Actividad 6 — Aplicación web con arquitectura de microservicios

**Universidad Técnica de Manabí — Desarrollo de Aplicaciones Web — Unidad 3**

Sistema funcional de **biblioteca** construido con **tres microservicios REST independientes**, una interfaz web y tres bases SQLite. Implementado con **Python y su biblioteca estándar**; no requiere instalar paquetes externos. Incluye **datos de demostración precargados automáticamente** (6 usuarios, 7 libros y 6 préstamos) y pruebas de casos correctos y de error.

## 1. Cómo ejecutar en Windows 10/11

1. Descargue y descomprima la carpeta `Actividad_6_Microservicios_Biblioteca`.
2. Compruebe que tenga **Python 3.10 o superior**. Abra la Terminal, PowerShell o Símbolo del sistema y ejecute:

   ```powershell
   py --version
   ```

   Si no tiene Python, instálelo desde https://www.python.org/downloads/ marcando **Add Python to PATH**. Si Windows no reconoce `py`, use `python` en los comandos siguientes.
3. Abra la carpeta extraída en el Explorador de archivos. Haga clic en la **barra de dirección**, escriba `cmd` y presione Enter.
   **Alternativa fácil:** también puede hacer doble clic en `INICIAR_EN_WINDOWS.bat`.
4. Ejecute:

   ```powershell
   py iniciar.py
   ```

   También funciona `python iniciar.py`.
5. Abra **http://127.0.0.1:5000** en Chrome o Edge.
6. Para detener los cuatro servidores, regrese a la consola y presione **Ctrl + C**.

**Importante:** no cierre la consola mientras utiliza la aplicación. Las bases de datos se crean automáticamente en `datos/` durante el primer inicio; los datos permanecen después de cerrar y abrir de nuevo.

### Datos de ejemplo automáticos

La **primera vez que se inicia la aplicación** mediante `iniciar.py`, el proyecto incorpora mediante solicitudes **HTTP REST** los siguientes **datos ficticios**:

- **6 usuarios** de demostración.
- **7 libros** con sus existencias iniciales.
- **6 préstamos**: 4 activos y 2 devueltos.
- **Un libro agotado** para demostrar el rechazo de préstamos sin disponibilidad.

**Contadores esperados en una instalación limpia:** 6 usuarios, 7 títulos, 11 ejemplares disponibles y 4 préstamos activos. El historial muestra 6 operaciones.

Los registros de ejemplo son idempotentes: reiniciar el proyecto no crea duplicados, y se respetan datos añadidos manualmente. Para cargar los ejemplos en una versión antigua que ya se encuentre abierta, ejecute `CARGAR_EJEMPLOS_EN_WINDOWS.bat`. Los detalles completos están en `EJEMPLOS_Y_CASOS_DE_PRUEBA.md`.

**No publique las bases `.db` en GitHub:** se generan localmente y `.gitignore` las excluye. Los ejemplos se reproducen desde el código.


## 2. Arquitectura y separación de responsabilidades

```text
NAVEGADOR WEB
    |
    v HTTP /api
FRONTEND + API GATEWAY  (puerto 5000)
    |                        |                         |
    v                        v                         v
USUARIOS (5001)         LIBROS (5002)            PRÉSTAMOS (5003)
    |                        |                         |
usuarios.db              libros.db               prestamos.db
                                                      |
                            validación HTTP GET ------+----> USUARIOS /usuarios/{id}
                            validación HTTP GET ------+----> LIBROS /libros/{id}
                            reserva HTTP POST --------+----> LIBROS /libros/{id}/reservar
```

**Las tablas y archivos de bases de datos son independientes**:

| Servicio | Puerto | Archivo SQLite | Tabla principal | Responsabilidad |
|---|---:|---|---|---|
| Usuarios | 5001 | `datos/usuarios.db` | `usuarios` | Registrar y consultar usuarios. |
| Libros | 5002 | `datos/libros.db` | `libros` | Registrar, consultar y reservar ejemplares. |
| Préstamos | 5003 | `datos/prestamos.db` | `prestamos` | Validar usuario y disponibilidad y registrar historial. |
| Gateway + interfaz | 5000 | Ninguna | Ninguna | Servir la aplicación HTML/CSS/JS y reenviar solicitudes REST. |

Ningún microservicio accede mediante SQL a la base de datos de otro microservicio. **Préstamos consulta a Usuarios y Libros por HTTP** antes de registrar un préstamo, y solicita una reserva atómica al servicio de Libros.

## 3. Funciones disponibles y endpoints

| Servicio | Método | Endpoint | Resultado |
|---|---|---|---|
| Usuarios | POST | `/usuarios` | Registra usuario (201). |
| Usuarios | GET | `/usuarios` | Lista usuarios. |
| Usuarios | GET | `/usuarios/{id}` | Busca un usuario para validación. |
| Libros | POST | `/libros` | Registra libro con número de copias (201). |
| Libros | GET | `/libros` | Lista catálogo completo. |
| Libros | GET | `/libros/disponibles` | Lista solamente libros con copias disponibles. |
| Libros | GET | `/libros/{id}` | Consulta un libro para validación. |
| Libros | POST | `/libros/{id}/reservar` | Decrementa una copia disponible con SQL atómico. |
| Libros | POST | `/libros/{id}/liberar` | Repone una copia. |
| Préstamos | POST | `/prestamos` | Valida usuario y libro vía HTTP y registra préstamo (201). |
| Préstamos | GET | `/prestamos` | Devuelve historial. |
| Préstamos | PATCH | `/prestamos/{id}/devolver` | Función adicional: devolución y reposición. |

Cada servicio tiene `GET /health` para comprobar que se encuentra activo.

La interfaz usa las mismas rutas con prefijo `/api`, por ejemplo: `http://127.0.0.1:5000/api/usuarios`. También se pueden probar los microservicios directamente en sus puertos.

### Ejemplos de mensajes JSON

Crear usuario (POST `/api/usuarios`):

```json
{"nombre":"Ana Torres","correo":"ana@ejemplo.com"}
```

Crear libro (POST `/api/libros`):

```json
{"titulo":"Introducción a Python","autor":"Autor de ejemplo","copias_totales":2}
```

Registrar préstamo (POST `/api/prestamos`):

```json
{"usuario_id":1,"libro_id":1}
```

El resultado de la última solicitud será **201 Created** si el usuario existe y hay un ejemplar disponible; si el usuario o el libro no existe, se rechaza con **422**; si el libro está agotado, se rechaza con **409**.

## 4. Comprobación automática de la arquitectura

Desde la misma carpeta, ejecute:

```powershell
py tests/verificar.py
```

En Windows también puede hacer doble clic en `VERIFICAR_EN_WINDOWS.bat`.

Para comprobar **también los ejemplos precargados**, ejecute `VERIFICAR_TODO_EN_WINDOWS.bat`, que ejecuta la batería original de 24 comprobaciones y otra batería de **23 verificaciones adicionales**. Ambas usan bases temporales sin alterar los datos de la aplicación.


Este comando inicia cuatro servidores de prueba en **otros puertos libres** y comprueba por HTTP: altas y consultas, duplicados, validación entre microservicios, préstamos, rechazo por falta de existencias, historial, devolución y **tres archivos SQLite independientes**. Usa bases temporales y **no modifica los datos personales de su aplicación**.

## 5. Evidencias sugeridas para el informe PDF

1. Terminal con los cuatro servicios levantados y URL de acceso.
2. Interfaz principal de biblioteca en el navegador.
3. Registro y listado de un usuario.
4. Registro de un libro y sus existencias.
5. Préstamo correcto y registro en el historial (validación real entre servicios).
6. Libro agotado y mensaje de rechazo ante otro préstamo.
7. Devolución, recuperación de la disponibilidad e historial actualizado.
8. Resultado de `py tests/verificar.py` mostrando las verificaciones satisfactorias.
9. Árbol del código y los tres scripts SQL en el editor.
10. Repositorio GitHub del grupo con la carpeta de la actividad.

**No se deben presentar capturas simuladas.** Tome las capturas cuando ejecute realmente el proyecto en su equipo. En `PLANTILLA_INFORME.md` hay una estructura de reporte y espacios para evidencias y aportes.

## 6. Repositorio GitHub

Repositorio observado en la evidencia de la actividad:

https://github.com/RobertoAgila/trabajos-desarrollo-aplicaciones-web/tree/main/Actividad_6_Microservicios_Biblioteca

La carpeta `Actividad_6_Microservicios_Biblioteca/` fue subida en este repositorio. Suba los cambios de esta versión sin borrar las actividades anteriores. No suba las bases de datos `.db`, que están excluidas mediante `.gitignore`.

## 7. Estructura del código

```text
Actividad_6_Microservicios_Biblioteca/
├── iniciar.py
├── README.md
├── EJEMPLOS_Y_CASOS_DE_PRUEBA.md
├── cargar_ejemplos.py
├── CARGAR_EJEMPLOS_EN_WINDOWS.bat
├── VERIFICAR_TODO_EN_WINDOWS.bat
├── PLANTILLA_INFORME.md
├── APORTES_DEL_GRUPO.md
├── .gitignore
├── servicios/
│   ├── comun.py
│   ├── usuarios/app.py
│   ├── libros/app.py
│   └── prestamos/app.py
├── frontend/
│   ├── servidor.py
│   ├── index.html
│   ├── estilos.css
│   └── aplicacion.js
├── sql/
│   ├── usuarios.sql
│   ├── libros.sql
│   └── prestamos.sql
├── tests/
│   ├── verificar.py
│   └── verificar_ejemplos.py
└── datos/
    └── .gitkeep
```

## 8. Alcance y consideraciones

Es un proyecto **académico local**, no un sistema de biblioteca en producción. No incluye usuarios con contraseña, permisos empresariales ni transacciones distribuidas completamente tolerantes a fallos. Incorpora un mecanismo básico de compensación si una reserva se confirma pero falla el registro del préstamo. En un sistema real se deberían agregar autenticación, auditoría, pruebas de carga, reintentos y un patrón Saga u otro mecanismo más robusto de consistencia entre servicios.

El material didáctico de la Unidad 3 destaca la autonomía de cada microservicio, la comunicación mediante API y la separación de datos. Esta implementación sigue esos principios utilizando el stack estándar de Python con SQLite.

## 9. Publicación y actualización de GitHub

La publicación del **código fuente** en GitHub permite revisar todos los archivos y cumplir la exigencia del repositorio de grupo, pero **GitHub Pages no ejecuta servidores Python**. Para utilizar la aplicación dinámica es necesario ejecutarla localmente como se explica en la sección 1 o desplegar sus cuatro procesos en un proveedor compatible.

Para actualizar la versión del repositorio, conserve la carpeta `Actividad_6_Microservicios_Biblioteca` y reemplace los archivos de código existentes con los archivos de esta versión. Una actualización por Git/GitHub Desktop es más segura para reemplazar muchos archivos que la carga manual por la web. El archivo `APORTES_DEL_GRUPO.md` es una **plantilla**: complete exclusivamente las contribuciones reales de cada integrante antes de presentar el informe.
