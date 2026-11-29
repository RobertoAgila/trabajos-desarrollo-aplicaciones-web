# Universidad Técnica de Manabí

**Carrera:** Tecnologías de la Información  
**Asignatura:** Desarrollo de Aplicaciones Web  
**Unidad 3:** Arquitectura de Microservicios  
**Actividad #6:** Aplicación Web con Arquitectura de Microservicios  
**Sistema:** Biblioteca web — Usuarios, Libros y Préstamos  
**Integrantes:** [Completar con el grupo real]  
**Fecha:** [Completar]

## 1. Introducción

Esta actividad consiste en el diseño e implementación de una aplicación web para gestionar usuarios, libros y préstamos mediante una arquitectura de microservicios. La solución separa responsabilidades, mantiene una base de datos SQLite independiente para cada microservicio y permite la comunicación mediante APIs REST. El servicio de Préstamos debe verificar por HTTP la existencia del usuario y la disponibilidad del libro antes de registrar una operación.

## 2. Objetivo general

Implementar una aplicación web de gestión bibliotecaria basada en tres microservicios independientes, integrados mediante APIs REST y consumidos desde una interfaz web.

## 3. Objetivos específicos

- Implementar los servicios de Usuarios, Libros y Préstamos.
- Diseñar tablas SQLite independientes para cada servicio.
- Validar en Préstamos la existencia del usuario y la disponibilidad del libro mediante llamadas HTTP a los otros servicios.
- Crear un frontend que registre y consulte usuarios, libros y préstamos.
- Documentar el código, los aportes y las pruebas mediante evidencias reales.

## 4. Marco teórico

La arquitectura de microservicios organiza una aplicación en servicios autónomos con responsabilidades delimitadas. Según el compendio de la Unidad 3 de la asignatura, los servicios se comunican mediante interfaces definidas y pueden conservar sus propios datos. La puerta de enlace API permite ofrecer un punto de entrada unificado para los clientes. Los principios se aplican al proyecto mediante tres procesos HTTP, almacenamiento independiente y un gateway para el frontend.

**Fuente principal:** Compendio del estudiante, Unidad 3, Desarrollo de Aplicaciones Web, páginas 12–19 del PDF entregado en la asignatura. [Añadir referencia bibliográfica institucional según la portada completa del documento].

## 5. Diseño de la arquitectura

| Componente | Puerto | Base de datos | Responsabilidad |
|---|---:|---|---|
| Frontend y gateway | 5000 | — | Interfaz y enrutamiento REST |
| Usuarios | 5001 | usuarios.db | Registro y consulta de usuarios |
| Libros | 5002 | libros.db | Registro y disponibilidad |
| Préstamos | 5003 | prestamos.db | Validación cruzada e historial |

**Diagrama:** [Incluir diagrama de componentes a partir del README del proyecto].

## 6. Implementación

### 6.1. Microservicio Usuarios

[Describir POST /usuarios, GET /usuarios y tabla SQL. Adjuntar evidencia de registro.]

### 6.2. Microservicio Libros

[Describir POST /libros, GET /libros/disponibles y reserva atómica. Adjuntar evidencia.]

### 6.3. Microservicio Préstamos

[Describir GET a Usuarios y Libros, la reserva POST y el registro de historial en prestamos.db. Adjuntar evidencia.]

### 6.4. Frontend web

[Explicar cómo index.html y aplicacion.js consumen el gateway /api con fetch. Adjuntar captura de la interfaz completa.]

## 7. Pruebas y resultados

**Casos precargados de demostración:** el script `cargar_ejemplos.py` crea, mediante las APIs de cada microservicio, seis usuarios ficticios, siete libros y seis préstamos (cuatro activos y dos devueltos). Incluye un libro agotado y permite demostrar validaciones HTTP 422 y 409. Consulte `EJEMPLOS_Y_CASOS_DE_PRUEBA.md`. Esos son **datos del proyecto**; solo describa como resultados observados los que verifique realmente ejecutándolo.


| Caso | Resultado esperado | Resultado observado | Figura |
|---|---|---|---|
| Crear usuario | HTTP 201 | [Completar tras ejecutar] | [Figura __] |
| Crear libro | HTTP 201 | [Completar tras ejecutar] | [Figura __] |
| Préstamo válido | HTTP 201 e historial | [Completar tras ejecutar] | [Figura __] |
| Usuario inexistente | HTTP 422 | [Completar tras ejecutar] | [Figura __] |
| Libro sin disponibilidad | HTTP 409 | [Completar tras ejecutar] | [Figura __] |
| Historial de préstamos | HTTP 200 | [Completar tras ejecutar] | [Figura __] |
| Devolución (extra) | HTTP 200 y disponibilidad restaurada | [Completar tras ejecutar] | [Figura __] |

**Capturas:** [Insertar imágenes originales de la aplicación y consola.]

## 8. Tabla de aportes por integrante

[Copiar tabla completada de `APORTES_DEL_GRUPO.md`.]

## 9. Enlace al repositorio compartido

https://github.com/RobertoAgila/trabajos-desarrollo-aplicaciones-web/tree/main/Actividad_6_Microservicios_Biblioteca

[Confirmar que el directorio de la Actividad 6 esté efectivamente subido antes de entregar.]

## 10. Conclusiones

[Redactar conclusiones únicamente después de ejecutar el sistema, completar evidencias y comprobar las operaciones.]

## 11. Referencias bibliográficas

- Compendio de la asignatura Desarrollo de Aplicaciones Web. Unidad 3. Universidad Técnica de Manabí. [Completar datos editoriales].
- Python Software Foundation. (s. f.). *The Python standard library*. https://docs.python.org/3/library/
- SQLite. (s. f.). *SQLite documentation*. https://www.sqlite.org/docs.html

> **Formato final:** entregar en PDF con nombre según la indicación del aula. Esta plantilla necesita capturas reales, integrantes y resultados verificados antes de convertirse en el informe de entrega.
