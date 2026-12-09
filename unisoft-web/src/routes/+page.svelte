<script lang="ts">
  import { onMount } from 'svelte';
  type Chat = { session_id: string; titulo: string };
  let historial = $state<Chat[]>([]);
  let cargandoChat = $state(false);
  let restaurando = $state(true);
  let errorHistorial = $state('');
  let lateralVisible = $state(true);
  const clave = 'unisoft_sesion';
  let chatPorRenombrar = $state<Chat | null>(null);
  let tituloNuevo = $state('');
  let renombrando = $state(false);
  let errorRenombrar = $state('');
  let dialogoRenombrar = $state<HTMLDialogElement>();
  $effect(() => {
    if (chatPorRenombrar && dialogoRenombrar && !dialogoRenombrar.open) dialogoRenombrar.showModal();
  });

  function solicitarRenombrar(chat: Chat) {
    if (enviando || cargandoChat || eliminando || chatPorEliminar || renombrando) return;
    menuChat = null;
    tituloNuevo = chat.titulo;
    errorRenombrar = '';
    chatPorRenombrar = chat;
  }

  function cancelarRenombrar() {
    if (renombrando) return;
    chatPorRenombrar = null;
    errorRenombrar = '';
  }

  async function renombrarConversacion() {
    if (!token || !chatPorRenombrar || renombrando) return;
    const titulo = tituloNuevo.trim();
    if (!titulo || titulo.length > 150) {
      errorRenombrar = 'El título debe tener entre 1 y 150 caracteres.';
      return;
    }
    const id = chatPorRenombrar.session_id;
    renombrando = true;
    errorRenombrar = '';
    try {
      const r = await fetch(`/api/chats/${encodeURIComponent(id)}`, {
        method: 'PATCH',
        headers: { Authorization: `Bearer ${token}`, 'Content-Type': 'application/json' },
        body: JSON.stringify({ titulo })
      });
      if (r.status === 401) {
        renombrando = false;
        chatPorRenombrar = null;
        cerrarSesion();
        return;
      }
      const datos = await r.json();
      if (!r.ok) throw new Error(typeof datos.detail === 'string' ? datos.detail : 'No se pudo renombrar la conversación.');
      historial = historial.map(chat => chat.session_id === id ? { ...chat, titulo: datos.titulo } : chat);
      chatPorRenombrar = null;
    } catch (e) {
      errorRenombrar = e instanceof Error ? e.message : 'Error de conexión.';
    } finally {
      renombrando = false;
    }
  }

  let menuChat = $state<string | null>(null);
  let chatPorEliminar = $state<Chat | null>(null);
  let eliminando = $state(false);
  let errorEliminar = $state('');
  let dialogoEliminar = $state<HTMLDialogElement>();
  $effect(() => {
    if (chatPorEliminar && dialogoEliminar && !dialogoEliminar.open) dialogoEliminar.showModal();
  });

  function solicitarEliminar(chat: Chat) {
    if (enviando || cargandoChat || eliminando) return;
    menuChat = null;
    errorEliminar = '';
    chatPorEliminar = chat;
  }

  function cancelarEliminar() {
    if (eliminando) return;
    chatPorEliminar = null;
    errorEliminar = '';
  }

  async function eliminarConversacion() {
    if (!token || !chatPorEliminar || enviando || cargandoChat || eliminando) return;
    const id = chatPorEliminar.session_id;
    eliminando = true;
    errorEliminar = '';
    try {
      const r = await fetch(`/api/chats/${encodeURIComponent(id)}`, {
        method: 'DELETE',
        headers: { Authorization: `Bearer ${token}` }
      });
      if (r.status === 401) {
        eliminando = false;
        cerrarSesion();
        return;
      }
      if (!r.ok) {
        const datos = await r.json().catch(() => ({}));
        throw new Error(datos.detail || datos.error || 'No se pudo eliminar la conversación.');
      }
      historial = historial.filter(chat => chat.session_id !== id);
      chatPorEliminar = null;
      eliminando = false;
      if (sessionId === id) nuevaConversacion();
      await cargarHistorial();
    } catch (e) {
      errorEliminar = e instanceof Error ? e.message : 'Error de conexión.';
    } finally {
      eliminando = false;
    }
  }

  function guardarSesion() {
    if (token) sessionStorage.setItem(clave, JSON.stringify({ token, usuario, sessionId }));
  }

  async function cargarHistorial() {
    if (!token) return false;
    errorHistorial = '';
    try {
      const r = await fetch('/api/chats', { headers: { Authorization: `Bearer ${token}` } });
      if (r.status === 401) { cerrarSesion(); return false; }
      if (!r.ok) throw new Error('No se pudo recuperar el historial.');
      const datos = await r.json();
      if (!Array.isArray(datos)) throw new Error('Historial inválido.');
      historial = datos;
      return true;
    } catch (e) {
      errorHistorial = e instanceof Error ? e.message : 'Error de conexión.';
      return false;
    }
  }

  async function abrirChat(id: string) {
    if (!token || enviando || cargandoChat || eliminando || chatPorEliminar || chatPorRenombrar) return;
    menuChat = null;
    cargandoChat = true;
    errorHistorial = '';
    try {
      const r = await fetch(`/api/chats/${encodeURIComponent(id)}`, { headers: { Authorization: `Bearer ${token}` } });
      if (r.status === 401) { cerrarSesion(); return; }
      if (!r.ok) throw new Error('No se pudo abrir la conversación.');
      const datos = await r.json();
      if (!Array.isArray(datos.mensajes)) throw new Error('Mensajes inválidos.');
      conversaciones = datos.mensajes.map((m: { role: string; content: string }): Conversacion => ({ rol: m.role === 'user' ? 'usuario' : 'asistente', texto: m.content }));
      sessionId = id;
      mensaje = '';
      quitarArchivo();
      estadoAgente = 'Listo para conversar';
      guardarSesion();
    } catch (e) {
      errorHistorial = e instanceof Error ? e.message : 'Error de conexión.';
    } finally { cargandoChat = false; }
  }

  onMount(async () => {
    try {
      const guardado = JSON.parse(sessionStorage.getItem(clave) || 'null');
      if (guardado && typeof guardado.token === 'string') {
        token = guardado.token;
        usuario = String(guardado.usuario ?? '');
        if (await cargarHistorial()) {
          if (historial.some(c => c.session_id === guardado.sessionId)) await abrirChat(guardado.sessionId);
          else guardarSesion();
        } else if (token) { token = null; usuario = ''; }
      }
    } catch { sessionStorage.removeItem(clave); token = null; }
    finally { restaurando = false; }
  });

  type Conversacion = {
    rol: 'usuario' | 'asistente';
    texto: string;
  };

  type EventoAgno = {
    event?: string;
    content?: string;
    session_id?: string;
    [clave: string]: unknown;
  };

  let usuario = $state('');
  let contrasena = $state('');
  let token = $state<string | null>(null);
  let autenticando = $state(false);
  let errorLogin = $state('');

  let modoRegistro = $state(false);
  let confirmacion = $state('');
  let avisoRegistro = $state('');

  function cambiarModo() {
    modoRegistro = !modoRegistro;
    contrasena = '';
    confirmacion = '';
    errorLogin = '';
    avisoRegistro = '';
  }

  async function registrarCuenta() {
    if (autenticando) return;
    errorLogin = '';
    if (!/^[a-zA-Z0-9_]{3,50}$/.test(usuario.trim())) {
      errorLogin = 'Usuario: entre 3 y 50 letras, números o guiones bajos.';
      return;
    }
    if (contrasena.length < 8 || contrasena.length > 128 || !contrasena.trim()) {
      errorLogin = 'La contraseña debe tener entre 8 y 128 caracteres.';
      return;
    }
    if (contrasena !== confirmacion) {
      errorLogin = 'Las contraseñas no coinciden.';
      return;
    }
    autenticando = true;
    try {
      const r = await fetch('/api/register', {
        method: 'POST', headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ usuario: usuario.trim(), contrasena, confirmacion })
      });
      const datos = await r.json();
      if (!r.ok) throw new Error(typeof datos.detail === 'string' ? datos.detail : 'No se pudo registrar la cuenta.');
      cambiarModo();
      avisoRegistro = 'Cuenta creada correctamente. Ya puedes iniciar sesión.';
    } catch (e) {
      errorLogin = e instanceof Error ? e.message : 'Error de conexión.';
    } finally { autenticando = false; }
  }

  async function iniciarSesion() {
    if (!usuario.trim() || !contrasena || autenticando) return;
    autenticando = true;
    errorLogin = '';
    try {
      const respuesta = await fetch('/api/login', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ usuario: usuario.trim(), contrasena })
      });
      if (!respuesta.ok) {
        errorLogin = respuesta.status === 401
          ? 'Usuario o contraseña incorrectos.'
          : 'No se pudo iniciar sesión. Revisa el servidor.';
        return;
      }
      const datos = await respuesta.json();
      if (typeof datos.token !== 'string' || !datos.token) {
        throw new Error('El servidor no entregó un token válido.');
      }
      token = datos.token;
      contrasena = '';
      nuevaConversacion();
      await cargarHistorial();
    } catch (error) {
      errorLogin = error instanceof Error ? error.message : 'Error de conexión.';
    } finally {
      autenticando = false;
    }
  }

  function cerrarSesion() {
    if (enviando || eliminando || renombrando) return;
    chatPorRenombrar = null;
    menuChat = null;
    chatPorEliminar = null;
    errorEliminar = '';
    token = null;
    historial = [];
    errorHistorial = '';
    sessionStorage.removeItem(clave);
    contrasena = '';
    usuario = '';
    nuevaConversacion();
  }

  let mensaje = $state('');
  let archivoSeleccionado = $state<File | null>(null);
  let errorArchivo = $state('');
  let selectorArchivo = $state<HTMLInputElement>();

  const formatosPermitidos = ['.pdf', '.docx', '.txt', '.py', '.csv'];
  const tamanoMaximo = 5 * 1024 * 1024;

  function seleccionarArchivo(evento: Event) {
    const entrada = evento.currentTarget as HTMLInputElement;
    const archivo = entrada.files?.[0] ?? null;
    errorArchivo = '';
    if (!archivo) return;

    const extension = '.' + (archivo.name.split('.').pop() ?? '').toLowerCase();
    if (!formatosPermitidos.includes(extension)) {
      errorArchivo = 'Formato no permitido. Usa PDF, DOCX, TXT, PY o CSV.';
      entrada.value = '';
      return;
    }
    if (archivo.size > tamanoMaximo) {
      errorArchivo = 'El archivo supera el límite de 5 MB.';
      entrada.value = '';
      return;
    }
    if (archivo.size === 0) {
      errorArchivo = 'El archivo está vacío.';
      entrada.value = '';
      return;
    }
    archivoSeleccionado = archivo;
  }

  function quitarArchivo() {
    archivoSeleccionado = null;
    errorArchivo = '';
    if (selectorArchivo) selectorArchivo.value = '';
  }

  async function prepararMensajeArchivo(archivo: File, autorizacion: string, pregunta: string): Promise<string> {
    const formulario = new FormData();
    formulario.append('archivo', archivo);
    const subida = await fetch('/api/archivos/subir', {
      method: 'POST',
      headers: { Authorization: autorizacion },
      body: formulario
    });
    const datosSubida = await subida.json();
    if (!subida.ok || typeof datosSubida.id !== 'string') {
      throw new Error(String(datosSubida.error ?? 'No se pudo subir el archivo.'));
    }

    const solicitud = pregunta || 'Analiza este documento y explica sus puntos principales de forma clara.';
    return `${solicitud}\n\nDOCUMENTO ADJUNTO: ${datosSubida.id}`;
  }

  let enviando = $state(false);
  let sessionId = $state<string | null>(null);
  let estadoAgente = $state('Listo para conversar');

  const bienvenida =
    '¡Hola! Soy UniSoft IA, tu asistente académico. Puedo ayudarte con programación, ingeniería de software e inteligencia artificial.';

  let conversaciones = $state<Conversacion[]>([
    { rol: 'asistente', texto: bienvenida }
  ]);

  function procesarEvento(
    bloque: string,
    respuestaActual: Conversacion
  ) {
    const lineas = bloque.split(/\r?\n/);
    let nombreEvento = '';
    const datos: string[] = [];

    for (const linea of lineas) {
      if (linea.startsWith('event:')) {
        nombreEvento = linea.slice(6).trim();
      }

      if (linea.startsWith('data:')) {
        datos.push(linea.slice(5).trimStart());
      }
    }

    if (datos.length === 0) return;

    try {
      const evento = JSON.parse(datos.join('\n')) as EventoAgno;
      const tipo = evento.event || nombreEvento;

      if (evento.session_id) {
        sessionId = evento.session_id;
        guardarSesion();
      }

      switch (tipo) {
        case 'RunStarted':
          estadoAgente = 'Iniciando respuesta...';
          break;

        case 'PreHookStarted':
          estadoAgente = 'Consultando información académica...';
          break;

        case 'PreHookCompleted':
          estadoAgente = 'Preparando respuesta...';
          break;

        case 'ModelRequestStarted':
          estadoAgente = 'Qwen está procesando la pregunta...';
          break;

        case 'RunContent':
          if (typeof evento.content === 'string') {
            respuestaActual.texto += evento.content;
            estadoAgente = 'Escribiendo respuesta...';
          }
          break;

        case 'RunCompleted':
          estadoAgente = 'Respuesta completada';
          break;

        case 'RunError':
          respuestaActual.texto +=
            '\nOcurrió un error al generar la respuesta.';
          estadoAgente = 'Error en el agente';
          break;
      }
    } catch (error) {
      console.error('No se pudo interpretar un evento SSE:', error);
    }
  }

  async function enviarMensaje() {
    const texto = mensaje.trim();

    const archivo = archivoSeleccionado;
    if ((!texto && !archivo) || enviando || cargandoChat || eliminando || chatPorEliminar || chatPorRenombrar || !token) return;
    menuChat = null;

    conversaciones.push({
      rol: 'usuario',
      texto: archivo ? `${texto || 'Analiza este documento.'}\n📎 ${archivo.name}` : texto
    });

    mensaje = '';
    enviando = true;
    estadoAgente = 'Conectando con UniSoft IA...';

    const respuestaActual = $state<Conversacion>({
      rol: 'asistente',
      texto: ''
    });

    conversaciones.push(respuestaActual);

    try {
      const mensajeParaAgente = archivo
        ? await prepararMensajeArchivo(archivo, `Bearer ${token}`, texto)
        : texto;

      if (archivo) quitarArchivo();

      const respuesta = await fetch('/api/chat', {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
          'Authorization': `Bearer ${token}`
        },
        body: JSON.stringify({
          mensaje: mensajeParaAgente,
          session_id: sessionId
        })
      });

      if (!respuesta.ok) {
        let descripcion = 'No se pudo conectar con Agno.';

        try {
          const datos = await respuesta.json();
          descripcion = datos.error || descripcion;
        } catch {
          // El servidor no devolvió JSON.
        }

        throw new Error(descripcion);
      }

      if (!respuesta.body) {
        throw new Error('El servidor no devolvió eventos SSE.');
      }

      const lector = respuesta.body.getReader();
      const decodificador = new TextDecoder();
      let pendiente = '';

      while (true) {
        const { done, value } = await lector.read();

        if (done) break;

        pendiente += decodificador.decode(value, {
          stream: true
        });

        pendiente = pendiente.replace(/\r\n/g, '\n');

        const bloques = pendiente.split('\n\n');
        pendiente = bloques.pop() ?? '';

        for (const bloque of bloques) {
          if (bloque.trim()) {
            procesarEvento(bloque, respuestaActual);
          }
        }
      }

      pendiente += decodificador.decode();
      pendiente = pendiente.replace(/\r\n/g, '\n');

      if (pendiente.trim()) {
        procesarEvento(pendiente, respuestaActual);
      }

      if (!respuestaActual.texto.trim()) {
        respuestaActual.texto =
          'El agente terminó sin devolver una respuesta.';
      }
    } catch (error) {
      respuestaActual.texto =
        error instanceof Error
          ? `Error: ${error.message}`
          : 'Ocurrió un error inesperado.';

      estadoAgente = 'Error de conexión';
    } finally {
      enviando = false;
      await cargarHistorial();
    }
  }

  function nuevaConversacion() {
    if (enviando || eliminando || chatPorEliminar || chatPorRenombrar) return;
    menuChat = null;

    sessionId = null;
    guardarSesion();
    mensaje = '';
    quitarArchivo();
    estadoAgente = 'Listo para conversar';

    conversaciones = [
      {
        rol: 'asistente',
        texto: bienvenida
      }
    ];
  }
</script>

<svelte:head>
  <title>UniSoft IA | Asistente Académico</title>
  <meta
    name="description"
    content="Asistente académico con Agno, SvelteKit y eventos SSE"
  />
</svelte:head>

<div class="aplicacion">
  {#if restaurando}
    <main class="pantalla-login">Recuperando sesión...</main>
  {:else if !token}
    <main class="pantalla-login">
      <form class="tarjeta-login" onsubmit={(evento) => { evento.preventDefault(); if (modoRegistro) registrarCuenta(); else iniciarSesion(); }}>
        <div class="logo logo-login">U</div>
        <h1>UniSoft IA</h1>
        <p>{modoRegistro ? 'Crea tu cuenta de estudiante.' : 'Inicia sesión con tu cuenta de estudiante para acceder al asistente académico.'}</p>
        <label for="usuario">Usuario</label>
        <input id="usuario" type="text" autocomplete="username" bind:value={usuario} required />
        <label for="contrasena">Contraseña</label>
        <input id="contrasena" type="password" autocomplete={modoRegistro ? 'new-password' : 'current-password'} bind:value={contrasena} required />
        {#if modoRegistro}
          <label for="confirmacion">Confirmar contraseña</label>
          <input id="confirmacion" type="password" autocomplete="new-password" bind:value={confirmacion} required />
        {/if}
        {#if avisoRegistro}<p role="status" class="aviso-registro">{avisoRegistro}</p>{/if}
        {#if errorLogin}<p class="error-login" role="alert">{errorLogin}</p>{/if}
        <button type="submit" disabled={autenticando || !usuario.trim() || !contrasena}>
          {autenticando ? 'Procesando...' : modoRegistro ? 'Registrarse' : 'Iniciar sesión'}
        </button>
        <button type="button" class="cambiar-modo" onclick={cambiarModo} disabled={autenticando}>{modoRegistro ? 'Volver a iniciar sesión' : 'Crear una cuenta'}</button>
      </form>
    </main>
  {:else}
  {#if lateralVisible}
  <aside class="barra-lateral">
    <div class="marca">
      <div class="logo">U</div>
      <div>
        <strong>UniSoft IA</strong>
        <span>Asistente académico</span>
      </div>
    </div>

    <button
      class="boton-nuevo"
      onclick={nuevaConversacion}
      disabled={enviando || cargandoChat || eliminando || chatPorEliminar !== null || chatPorRenombrar !== null}
    >
      + Nuevo chat
    </button>

    <div class="seccion historial">
      <p class="etiqueta">CONVERSACIONES</p>
      {#each historial as chat (chat.session_id)}
        <div class="fila-historial">
          <button class="chat-historial" class:seleccionado={sessionId === chat.session_id}
            title={chat.titulo} disabled={enviando || cargandoChat || eliminando || chatPorEliminar !== null || chatPorRenombrar !== null}
            onclick={() => abrirChat(chat.session_id)}>{chat.titulo}</button>
          <button type="button" class="opciones-chat" aria-label={`Opciones de ${chat.titulo}`}
            aria-expanded={menuChat === chat.session_id}
            disabled={enviando || cargandoChat || eliminando || chatPorEliminar !== null || chatPorRenombrar !== null}
            onclick={() => menuChat = menuChat === chat.session_id ? null : chat.session_id}>⋯</button>
        </div>
        {#if menuChat === chat.session_id}
          <button type="button" class="opcion-renombrar" onclick={() => solicitarRenombrar(chat)}>Renombrar</button>
          <button type="button" class="opcion-eliminar" onclick={() => solicitarEliminar(chat)}
            disabled={enviando || cargandoChat || eliminando}>Eliminar</button>
        {/if}
      {:else}
        <p class="sin-chats">No hay conversaciones todavía.</p>
      {/each}
    </div>

    <div class="pie-lateral">
      <div class="avatar">E</div>
      <div>
        <strong>{usuario}</strong>
        <span>Entorno local</span>
      </div>
    </div>
  </aside>
  {/if}

  <main class="principal">
    <header class="encabezado">
      <button class="cerrar-sesion" onclick={() => lateralVisible = !lateralVisible} aria-label="Mostrar u ocultar historial">☰</button>
      <div>
        <h1>Asistente académico</h1>
        <p>
          Tu espacio de aprendizaje con inteligencia artificial
        </p>
      </div>

      <button class="cerrar-sesion" onclick={cerrarSesion} disabled={enviando || cargandoChat || eliminando || chatPorEliminar !== null || chatPorRenombrar !== null}>Cerrar sesión</button>
      <span class="estado">
        <span class="punto"></span>
        Interfaz local
      </span>
    </header>

    <section class="chat">
      {#if errorHistorial}<p class="error-archivo" role="alert">{errorHistorial}</p>{/if}
      {#if cargandoChat}<p>Recuperando conversación...</p>{/if}
      <div class="mensajes">
        {#each conversaciones as conversacion, indice (indice)}
          <div
            class="fila-mensaje"
            class:usuario={conversacion.rol === 'usuario'}
          >
            <div class="icono-mensaje">
              {conversacion.rol === 'usuario' ? 'E' : 'U'}
            </div>

            <div class="burbuja">
              <strong>
                {conversacion.rol === 'usuario'
                  ? 'Tú'
                  : 'UniSoft IA'}
              </strong>

              {#if conversacion.texto}
                <p>{conversacion.texto}</p>
              {:else if enviando}
                <p class="cargando">
                  {estadoAgente}
                </p>
              {/if}
            </div>
          </div>
        {/each}
      </div>

      <div class="zona-inferior">
        {#if enviando}
          <p class="estado-proceso">
            <span class="punto"></span>
            {estadoAgente}
          </p>
        {/if}

        {#if archivoSeleccionado}
          <div class="archivo-adjunto">
            <span>📎 {archivoSeleccionado.name}</span>
            <button type="button" onclick={quitarArchivo} disabled={enviando || cargandoChat || eliminando || chatPorEliminar !== null || chatPorRenombrar !== null} aria-label="Quitar archivo">×</button>
          </div>
        {/if}
        {#if errorArchivo}
          <p class="error-archivo" role="alert">{errorArchivo}</p>
        {/if}

        <form
          class="formulario"
          onsubmit={(evento) => {
            evento.preventDefault();
            enviarMensaje();
          }}
        >
          <input
            type="file"
            accept=".pdf,.docx,.txt,.py,.csv"
            bind:this={selectorArchivo}
            onchange={seleccionarArchivo}
            disabled={enviando || cargandoChat || eliminando || chatPorEliminar !== null || chatPorRenombrar !== null}
            class="selector-archivo"
            aria-label="Seleccionar documento"
          />
          <button
            type="button"
            class="boton-adjuntar"
            onclick={() => selectorArchivo?.click()}
            disabled={enviando || cargandoChat || eliminando || chatPorEliminar !== null || chatPorRenombrar !== null}
            aria-label="Adjuntar archivo"
            title="Adjuntar PDF, Word, TXT, PY o CSV"
          >📎</button>
          <input
            bind:value={mensaje}
            placeholder="Escribe tu pregunta académica..."
            aria-label="Escribe tu pregunta académica"
            disabled={enviando || cargandoChat || eliminando || chatPorEliminar !== null || chatPorRenombrar !== null}
          />

          <button
            type="submit"
            disabled={(!mensaje.trim() && !archivoSeleccionado) || enviando || cargandoChat || eliminando || chatPorEliminar !== null || chatPorRenombrar !== null}
          >
            {enviando ? 'Pensando...' : 'Enviar'}
          </button>
        </form>

        <p class="aviso">
          UniSoft IA · Agno + Ollama + Qwen · Eventos SSE
        </p>
      </div>
    </section>
  </main>
  {/if}
</div>

{#if chatPorEliminar}
  <dialog bind:this={dialogoEliminar} class="confirmacion" oncancel={(e) => { e.preventDefault(); cancelarEliminar(); }} aria-labelledby="titulo-eliminar" aria-describedby="detalle-eliminar">
      <h2 id="titulo-eliminar">¿Eliminar conversación?</h2>
      <p id="detalle-eliminar">Se eliminará permanentemente «{chatPorEliminar.titulo}». Esta acción no se puede deshacer.</p>
      {#if errorEliminar}<p class="error-archivo" role="alert">{errorEliminar}</p>{/if}
      <div class="acciones-confirmacion">
        <button type="button" class="cancelar-eliminar" onclick={cancelarEliminar} disabled={eliminando}>Cancelar</button>
        <button type="button" class="confirmar-eliminar" onclick={eliminarConversacion} disabled={eliminando}>{eliminando ? 'Eliminando...' : 'Eliminar'}</button>
      </div>
  </dialog>
{/if}

{#if chatPorRenombrar}
  <dialog bind:this={dialogoRenombrar} class="confirmacion" oncancel={(e) => { e.preventDefault(); cancelarRenombrar(); }} aria-labelledby="titulo-renombrar">
    <h2 id="titulo-renombrar">Renombrar conversación</h2>
    <form onsubmit={(e) => { e.preventDefault(); renombrarConversacion(); }}>
      <label for="titulo-nuevo">Nuevo título</label>
      <input id="titulo-nuevo" class="entrada-titulo" bind:value={tituloNuevo} maxlength={150} required disabled={renombrando} />
      {#if errorRenombrar}<p class="error-archivo" role="alert">{errorRenombrar}</p>{/if}
      <div class="acciones-confirmacion">
        <button type="button" class="cancelar-eliminar" onclick={cancelarRenombrar} disabled={renombrando}>Cancelar</button>
        <button type="submit" class="guardar-titulo" disabled={renombrando || !tituloNuevo.trim()}>{renombrando ? 'Guardando...' : 'Guardar'}</button>
      </div>
    </form>
  </dialog>
{/if}

<style>
  .opcion-renombrar { display: block; margin: 3px 0 3px auto; padding: 9px 15px; border: 0; border-radius: 8px; background: #243957; color: #dbe5f5; cursor: pointer; }
  .entrada-titulo { width: 100%; padding: 12px; margin: 8px 0; border: 1px solid #dce4ef; border-radius: 9px; }
  .guardar-titulo { background: #3975ed; color: white; border: 0; }

  .pantalla-login { min-height: 100vh; flex: 1; display: grid; place-items: center; padding: 24px; background: #f3f6fb; }
  .tarjeta-login { width: min(420px, 100%); padding: 36px; background: white; border: 1px solid #e5eaf2; border-radius: 18px; box-shadow: 0 14px 40px #101b3212; display: flex; flex-direction: column; gap: 13px; }
  .logo-login { margin: 0 auto; }
  .tarjeta-login h1 { text-align: center; margin: 4px 0 0; font-size: 26px; }
  .tarjeta-login p { text-align: center; color: #64748b; font-size: 14px; line-height: 1.5; margin: 0 0 12px; }
  .tarjeta-login label { font-size: 13px; font-weight: bold; }
  .tarjeta-login input { border: 1px solid #dce4ef; border-radius: 9px; padding: 12px; outline-color: #3975ed; }
  .tarjeta-login button { margin-top: 8px; padding: 13px; border: 0; border-radius: 9px; background: #3975ed; color: white; cursor: pointer; }
  .tarjeta-login button:disabled { opacity: .55; cursor: not-allowed; }
  .tarjeta-login small { color: #94a3b8; text-align: center; }
  .tarjeta-login .error-login { color: #b91c1c; margin: 0; text-align: left; }
  .tarjeta-login .cambiar-modo { background: #eaf1ff; color: #274d8f; }
  .tarjeta-login .aviso-registro { color: #25805b; }
  .cerrar-sesion { border: 1px solid #dce4ef; background: white; color: #334155; padding: 8px 12px; border-radius: 9px; cursor: pointer; }
  .cerrar-sesion:disabled { opacity: .5; }

  :global(*) {
    box-sizing: border-box;
  }

  :global(body) {
    margin: 0;
    font-family: Arial, Helvetica, sans-serif;
    background: #f7f9fc;
    color: #1e293b;
  }

  :global(button),
  :global(input) {
    font: inherit;
  }

  .aplicacion {
    display: flex;
    min-height: 100vh;
  }

  .barra-lateral {
    width: 265px;
    background: #101b32;
    color: white;
    padding: 25px 18px;
    display: flex;
    flex-direction: column;
    gap: 35px;
  }

  .marca,
  .pie-lateral {
    display: flex;
    align-items: center;
    gap: 12px;
  }

  .logo,
  .avatar,
  .icono-mensaje {
    display: grid;
    place-items: center;
    font-weight: bold;
    flex-shrink: 0;
  }

  .logo {
    width: 43px;
    height: 43px;
    background: #3975ed;
    border-radius: 13px;
    font-size: 23px;
  }

  .marca strong,
  .pie-lateral strong {
    display: block;
    font-size: 15px;
  }

  .marca span,
  .pie-lateral span {
    display: block;
    color: #a7b5cd;
    font-size: 12px;
    margin-top: 4px;
  }

  .boton-nuevo {
    background: #3975ed;
    border: none;
    color: white;
    border-radius: 10px;
    padding: 13px;
    cursor: pointer;
    text-align: left;
  }

  .boton-nuevo:hover {
    background: #2863d5;
  }

  .boton-nuevo:disabled {
    opacity: 0.6;
    cursor: not-allowed;
  }

  .etiqueta {
    color: #8fa1c0;
    font-size: 11px;
    letter-spacing: 1px;
    margin-bottom: 16px;
  }

  .pie-lateral {
    margin-top: auto;
    border-top: 1px solid #30405b;
    padding-top: 20px;
  }

  .avatar {
    width: 38px;
    height: 38px;
    border-radius: 50%;
    background: #385075;
  }

  .principal {
    flex: 1;
    min-width: 0;
    display: flex;
    flex-direction: column;
  }

  .encabezado {
    background: white;
    padding: 22px 35px;
    border-bottom: 1px solid #e5eaf2;
    display: flex;
    justify-content: space-between;
    align-items: center;
    gap: 15px;
  }

  .encabezado h1 {
    font-size: 21px;
    margin: 0 0 7px;
  }

  .encabezado p {
    color: #718096;
    font-size: 13px;
    margin: 0;
  }

  .estado {
    color: #25805b;
    background: #e9f8f0;
    border-radius: 20px;
    padding: 8px 12px;
    font-size: 12px;
    white-space: nowrap;
  }

  .punto {
    display: inline-block;
    width: 7px;
    height: 7px;
    background: #2aaa73;
    border-radius: 50%;
    margin-right: 5px;
  }

  .chat {
    width: min(850px, 100%);
    margin: 0 auto;
    padding: 30px 25px;
    flex: 1;
    display: flex;
    flex-direction: column;
    min-height: 0;
  }

  .mensajes {
    flex: 1;
    display: flex;
    flex-direction: column;
    gap: 25px;
    padding: 20px 0;
  }

  .fila-mensaje {
    display: flex;
    gap: 12px;
    align-items: flex-start;
  }

  .fila-mensaje.usuario {
    flex-direction: row-reverse;
  }

  .icono-mensaje {
    width: 34px;
    height: 34px;
    background: #3975ed;
    color: white;
    border-radius: 10px;
  }

  .usuario .icono-mensaje {
    background: #64748b;
  }

  .burbuja {
    background: white;
    border: 1px solid #e5eaf2;
    border-radius: 14px;
    padding: 16px 19px;
    max-width: 85%;
    line-height: 1.6;
  }

  .usuario .burbuja {
    background: #eaf1ff;
    border-color: #d7e4ff;
  }

  .burbuja strong {
    font-size: 13px;
  }

  .burbuja p {
    margin: 7px 0 0;
    font-size: 14px;
    white-space: pre-wrap;
    overflow-wrap: anywhere;
  }

  .cargando,
  .estado-proceso {
    color: #3975ed;
    font-style: italic;
  }

  .zona-inferior {
    position: sticky;
    bottom: 0;
    background: #f7f9fc;
    padding-top: 12px;
  }

  .estado-proceso {
    font-size: 12px;
    margin: 0 0 10px;
  }

  .formulario {
    display: flex;
    gap: 10px;
    background: white;
    border: 1px solid #dce4ef;
    border-radius: 14px;
    padding: 9px;
  }

  .formulario input {
    flex: 1;
    min-width: 0;
    border: none;
    outline: none;
    padding: 12px;
    color: #1e293b;
  }

  .formulario button {
    border: none;
    border-radius: 9px;
    background: #3975ed;
    color: white;
    padding: 0 23px;
    cursor: pointer;
  }

  .formulario button:disabled {
    background: #a5b9df;
    cursor: not-allowed;
  }

  .selector-archivo { display: none; }
  .formulario .boton-adjuntar {
    background: #eaf1ff;
    color: #3975ed;
    padding: 0 13px;
    font-size: 20px;
  }
  .formulario .boton-adjuntar:hover { background: #dce8ff; }
  .formulario .boton-adjuntar:disabled { background: #eef1f6; color: #94a3b8; }
  .archivo-adjunto {
    display: flex;
    align-items: center;
    justify-content: space-between;
    gap: 12px;
    padding: 9px 12px;
    margin-bottom: 8px;
    border: 1px solid #d7e4ff;
    border-radius: 10px;
    background: #eaf1ff;
    color: #274d8f;
    font-size: 13px;
  }
  .archivo-adjunto span { overflow-wrap: anywhere; }
  .archivo-adjunto button {
    border: 0;
    background: transparent;
    color: #274d8f;
    cursor: pointer;
    font-size: 20px;
  }
  .error-archivo { color: #b91c1c; font-size: 13px; margin: 0 0 8px; }

  .aviso {
    text-align: center;
    color: #94a3b8;
    font-size: 11px;
    margin: 14px 0 0;
  }

  @media (max-width: 700px) {
    .barra-lateral { width: 190px; padding: 15px 10px; }
    .encabezado {
      padding: 18px;
    }

    .encabezado h1 {
      font-size: 17px;
    }

    .encabezado p,
    .estado {
      display: none;
    }

    .chat {
      padding: 15px;
    }
  }
  .aplicacion { height: 100dvh; overflow: hidden; }
  .pantalla-login { overflow: auto; }
  .barra-lateral { flex-shrink: 0; min-height: 0; gap: 20px; }
  .historial { flex: 1; min-height: 0; overflow-y: auto; }
  .chat-historial { display: block; width: 100%; text-align: left; border: 0; border-radius: 8px; padding: 12px; margin-bottom: 5px; background: transparent; color: #dbe5f5; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; cursor: pointer; }
  .chat-historial:hover, .chat-historial.seleccionado { background: #243957; color: white; }
  .chat-historial:disabled { opacity: .65; cursor: not-allowed; }
  .sin-chats { font-size: 13px; color: #a7b5cd; }
  .mensajes { min-height: 0; overflow-y: auto; }
  .zona-inferior { flex-shrink: 0; }
  .fila-historial { display: flex; align-items: center; gap: 4px; }
  .fila-historial .chat-historial { flex: 1; min-width: 0; margin-bottom: 0; }
  .opciones-chat { border: 0; background: transparent; color: #dbe5f5; border-radius: 8px; padding: 6px 9px; cursor: pointer; font-size: 20px; }
  .opciones-chat:hover { background: #243957; }
  .opcion-eliminar { display: block; margin: 3px 0 8px auto; padding: 9px 15px; border: 0; border-radius: 8px; background: #243957; color: #fca5a5; cursor: pointer; }
  .confirmacion::backdrop { background: #101b3280; }
  .confirmacion { width: min(420px, calc(100% - 40px)); border: 0; color: #1e293b; background: white; border-radius: 16px; padding: 24px; box-shadow: 0 15px 45px #101b3233; }
  .confirmacion h2 { margin: 0 0 14px; font-size: 20px; }
  .confirmacion p { line-height: 1.5; overflow-wrap: anywhere; }
  .acciones-confirmacion { display: flex; justify-content: flex-end; gap: 10px; margin-top: 20px; }
  .acciones-confirmacion button { border-radius: 9px; padding: 10px 16px; cursor: pointer; }
  .cancelar-eliminar { border: 1px solid #dce4ef; background: white; color: #334155; }
  .confirmar-eliminar { border: 0; background: #b91c1c; color: white; }
  .acciones-confirmacion button:disabled, .opciones-chat:disabled, .opcion-eliminar:disabled { opacity: .55; cursor: not-allowed; }
</style>
