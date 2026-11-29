# Datos de ejemplo y casos de prueba — Biblioteca UTM

**Todos los nombres, correos, títulos y autores de esta sección son ficticios; se crearon exclusivamente para las pruebas de la Actividad 6.**

## Datos que aparecen automáticamente al iniciar

La carga utiliza el archivo `cargar_ejemplos.py`. Se realiza **a través de los endpoints REST** de los tres microservicios; por ello se ejecutan las validaciones de existencia y disponibilidad exigidas por el docente.

### Usuarios (6)

| Nombre | Correo de prueba |
|---|---|
| Ana Torres | ana.torres@example.com |
| Luis Mendoza | luis.mendoza@example.com |
| María Cedeño | maria.cedeno@example.com |
| Carlos Mero | carlos.mero@example.com |
| Sofía Zambrano | sofia.zambrano@example.com |
| Daniel Vera | daniel.vera@example.com |

### Libros (7)

| Libro ficticio | Autor ficticio | Copias iniciales | Disponibles al terminar la carga |
|---|---|---:|---:|
| Fundamentos de Python | Elena Vivas | 2 | 1 |
| Desarrollo de Aplicaciones Web | Pedro Loor | 3 | 2 |
| Arquitectura de Microservicios | Verónica Mendoza | 1 | 0 |
| Bases de Datos Relacionales | Jorge Salazar | 2 | 2 |
| Introducción a Redes | Carmen Peña | 2 | 1 |
| APIs REST con JavaScript | David Vera | 3 | 3 |
| Seguridad Informática Básica | Lorena Mena | 2 | 2 |

### Historial de préstamos (6)

| Usuario | Libro | Estado inicial de demostración |
|---|---|---|
| Ana Torres | Fundamentos de Python | Activo |
| Luis Mendoza | Desarrollo de Aplicaciones Web | Activo |
| María Cedeño | Arquitectura de Microservicios | Activo (última copia) |
| Daniel Vera | Introducción a Redes | Activo |
| Carlos Mero | Bases de Datos Relacionales | Devuelto |
| Sofía Zambrano | APIs REST con JavaScript | Devuelto |

**Resultados iniciales esperados:** 6 usuarios, 7 títulos, **11 ejemplares disponibles**, 4 préstamos activos y 6 registros de préstamos en el historial, de los cuales 2 figuran como devueltos. Pueden variar si el estudiante realiza nuevas operaciones.

## Pruebas de funcionamiento solicitadas por la actividad

| Caso | Cómo verificarlo | Resultado esperado |
|---|---|---|
| Consulta de usuarios | Revisar tabla Usuarios | Se muestran seis registros ficticios |
| Registro de usuario | Añadir `Lector Ejemplo`, `lector.nuevo@example.com` | Aparece el nuevo usuario; HTTP 201 |
| Registro de libro | Añadir `Pruebas de Software`, `Autora Ejemplo`, 1 copia | Aparece el nuevo título disponible; HTTP 201 |
| Consulta de libros disponibles | Revisar catálogo y selector de préstamos | El libro agotado no aparece en el selector |
| Registrar préstamo | Seleccionar usuario y libro disponible | Nuevo historial y disminución de una copia; HTTP 201 |
| Usuario inexistente (API) | POST `/api/prestamos` con `usuario_id: 999999` | HTTP 422: usuario no existe |
| Libro inexistente (API) | POST `/api/prestamos` con `libro_id: 999999` | HTTP 422: libro no existe |
| Libro agotado (API) | POST con cualquier usuario válido y ID del libro agotado | HTTP 409: sin ejemplares |
| Devolución | Presionar **Devolver** en un préstamo activo | Estado devuelto y aumenta disponibilidad; HTTP 200 |
| Consulta de historial | Revisar tabla de préstamos | Aparecen activos y devueltos |
| Independencia de datos | Revisar `sql/*.sql` y archivos generados en `datos/` | Tres tablas principales en tres bases independientes |
| Pruebas automáticas | Ejecutar `VERIFICAR_TODO_EN_WINDOWS.bat` | 24 + 23 verificaciones superadas |

### Ejemplos JSON para Postman

**Crear usuario** · `POST http://127.0.0.1:5000/api/usuarios`

```json
{"nombre":"Lector Ejemplo","correo":"lector.nuevo@example.com"}
```

**Crear libro** · `POST http://127.0.0.1:5000/api/libros`

```json
{"titulo":"Pruebas de Software","autor":"Autora Ejemplo","copias_totales":1}
```

**Préstamo válido** · `POST http://127.0.0.1:5000/api/prestamos`

```json
{"usuario_id":1,"libro_id":1}
```

**Préstamo con usuario inexistente** · `POST http://127.0.0.1:5000/api/prestamos`

```json
{"usuario_id":999999,"libro_id":1}
```

**Consulta de libros disponibles** · `GET http://127.0.0.1:5000/api/libros/disponibles`

**Consulta del historial** · `GET http://127.0.0.1:5000/api/prestamos`

> Los identificadores `1` son ilustrativos: deben ajustarse a los IDs que aparezcan en la pantalla si existen datos anteriores.

## Mantenimiento y reinicios

- Al iniciar con `INICIAR_EN_WINDOWS.bat`, el sistema carga **solo registros faltantes**; no crea copias duplicadas en cada arranque.
- En una carpeta que ya contenía datos, los existentes se conservan. Puede agregar los faltantes sin borrar los suyos.
- Con el sistema ya funcionando, ejecute `CARGAR_EJEMPLOS_EN_WINDOWS.bat` para insertar ejemplos ausentes en la versión actual.
- Las bases `.db` se crean localmente y **no se publican en GitHub**.
- El servicio se puede iniciar sin autogenerar registros si se define la variable de entorno `BIBLIOTECA_EJEMPLOS=0` antes de ejecutar `iniciar.py`.

## Evidencias auténticas para el PDF

Capturar pantalla de: (1) inicio con contadores; (2) seis usuarios; (3) siete libros y uno agotado; (4) cuatro préstamos activos y dos devueltos; (5) un nuevo registro; (6) una devolución; (7) pruebas automáticas; (8) carpeta `servicios/` y `sql/` en GitHub. No presentar los resultados esperados como observados hasta ejecutarlos en el equipo de entrega.
