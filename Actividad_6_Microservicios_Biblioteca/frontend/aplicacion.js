/* Frontend: consume exclusivamente las APIs REST a través del gateway /api.
   No se conecta directamente a ninguna base de datos. */
'use strict';
const $ = (selector) => document.querySelector(selector);
let avisoTemporizador;

async function solicitar(ruta, opciones = {}) {
  const respuesta = await fetch('/api' + ruta, {
    ...opciones,
    headers: {'Content-Type': 'application/json', ...(opciones.headers || {})},
  });
  const datos = await respuesta.json();
  if (!respuesta.ok) throw new Error(datos.error || `Error HTTP ${respuesta.status}`);
  return datos;
}

function notificar(mensaje, error = false) {
  const caja = $('#notificacion');
  caja.textContent = mensaje; // textContent evita insertar HTML de datos externos.
  caja.hidden = false;
  caja.className = 'aviso' + (error ? ' error' : '');
  window.clearTimeout(avisoTemporizador);
  avisoTemporizador = window.setTimeout(() => { caja.hidden = true; }, 5500);
}

function celda(texto) {
  const td = document.createElement('td');
  td.textContent = String(texto ?? '');
  return td;
}

function filaVacia(tbody, columnas, mensaje) {
  const tr = document.createElement('tr');
  const td = celda(mensaje);
  td.className = 'vacio';
  td.colSpan = columnas;
  tr.append(td); tbody.append(tr);
}

function crearOpcion(valor, etiqueta) {
  const opcion = document.createElement('option');
  opcion.value = valor; opcion.textContent = etiqueta;
  return opcion;
}

function renderizar(usuarios, libros, prestamos) {
  $('#total-usuarios').textContent = usuarios.length;
  $('#total-libros').textContent = libros.length;
  $('#total-disponibles').textContent = libros.reduce((total, libro) => total + libro.disponibles, 0);
  $('#total-prestamos').textContent = prestamos.filter(p => p.estado === 'activo').length;
  const tu = $('#lista-usuarios'), tl = $('#lista-libros'), tp = $('#lista-prestamos');
  tu.replaceChildren(); tl.replaceChildren(); tp.replaceChildren();

  const seleccionAnteriorUsuario = $('#selector-usuario').value;
  const seleccionAnteriorLibro = $('#selector-libro').value;
  $('#selector-usuario').replaceChildren(crearOpcion('', 'Selecciona un usuario…'));
  $('#selector-libro').replaceChildren(crearOpcion('', 'Selecciona un libro…'));

  usuarios.forEach(u => {
    const tr = document.createElement('tr');
    tr.append(celda('#' + u.id), celda(u.nombre), celda(u.correo)); tu.append(tr);
    $('#selector-usuario').append(crearOpcion(u.id, u.nombre + ' (#' + u.id + ')'));
  });
  libros.forEach(l => {
    const tr = document.createElement('tr');
    const titulo = celda(l.titulo);
    const autor = document.createElement('small'); autor.textContent = ' · ' + l.autor;
    titulo.append(document.createElement('br'), autor);
    const estado = celda('');
    const chip = document.createElement('span');
    chip.className = 'chip ' + (l.disponibles > 0 ? 'verde' : 'rojo');
    chip.textContent = l.disponibles > 0 ? 'Disponible' : 'Agotado';
    estado.append(chip);
    tr.append(titulo, celda(l.disponibles + ' / ' + l.copias_totales), estado); tl.append(tr);
    if (l.disponibles > 0) $('#selector-libro').append(crearOpcion(l.id, l.titulo + ' (' + l.disponibles + ' disponibles)'));
  });
  prestamos.forEach(p => {
    const tr = document.createElement('tr');
    const estado = celda(''); const chip = document.createElement('span');
    chip.className = 'chip ' + (p.estado === 'activo' ? 'verde' : 'rojo');
    chip.textContent = p.estado === 'activo' ? 'Activo' : 'Devuelto';
    estado.append(chip);
    const accion = celda('');
    if (p.estado === 'activo') {
      const boton = document.createElement('button');
      boton.className = 'mini'; boton.type = 'button'; boton.textContent = 'Devolver';
      boton.addEventListener('click', () => devolver(p.id, boton));
      accion.append(boton);
    } else { accion.textContent = '—'; }
    tr.append(celda('#' + p.id), celda(p.usuario_nombre), celda(p.libro_titulo),
              celda(p.fecha_prestamo + ' UTC'), estado, accion); tp.append(tr);
  });
  if (!usuarios.length) filaVacia(tu, 3, 'Todavía no hay usuarios.');
  if (!libros.length) filaVacia(tl, 3, 'Todavía no hay libros.');
  if (!prestamos.length) filaVacia(tp, 6, 'Todavía no se han registrado préstamos.');
  $('#selector-usuario').value = seleccionAnteriorUsuario;
  $('#selector-libro').value = seleccionAnteriorLibro;
}

async function actualizar() {
  try {
    const [usuarios, libros, prestamos] = await Promise.all([
      solicitar('/usuarios'), solicitar('/libros'), solicitar('/prestamos')
    ]);
    renderizar(usuarios, libros, prestamos);
  } catch (error) { notificar('No se pudieron cargar los datos: ' + error.message, true); }
}

async function enviarFormulario(selector, ruta, crearDatos, mensaje) {
  const form = $(selector);
  form.addEventListener('submit', async (evento) => {
    evento.preventDefault();
    const boton = form.querySelector('button[type=submit]');
    boton.disabled = true;
    try {
      await solicitar(ruta, {method:'POST', body:JSON.stringify(crearDatos(new FormData(form)))});
      form.reset();
      await actualizar();
      notificar(mensaje);
    } catch (error) { notificar(error.message, true); }
    finally { boton.disabled = false; }
  });
}

async function devolver(id, boton) {
  boton.disabled = true;
  try {
    await solicitar('/prestamos/' + id + '/devolver', {method:'PATCH', body:'{}'});
    await actualizar();
    notificar('Devolución registrada. El ejemplar está nuevamente disponible.');
  } catch (error) { notificar(error.message, true); boton.disabled = false; }
}

// Cada formulario activa una llamada real al microservicio correspondiente.
enviarFormulario('#form-usuario', '/usuarios', d => ({nombre:d.get('nombre'), correo:d.get('correo')}), 'Usuario registrado correctamente.');
enviarFormulario('#form-libro', '/libros', d => ({titulo:d.get('titulo'), autor:d.get('autor'), copias_totales:Number(d.get('copias_totales'))}), 'Libro registrado correctamente.');
enviarFormulario('#form-prestamo', '/prestamos', d => ({usuario_id:Number(d.get('usuario_id')), libro_id:Number(d.get('libro_id'))}), 'Préstamo registrado después de validar usuario y libro.');
$('#actualizar').addEventListener('click', actualizar);
actualizar();
