import { json } from '@sveltejs/kit';
import type { RequestHandler } from './$types';

const AGNO_URL = 'http://127.0.0.1:7777';

const gestionarChat: RequestHandler = async ({ request, params, fetch }) => {
  try {
    const autorizacion = request.headers.get('Authorization');
    if (!autorizacion?.startsWith('Bearer ')) {
      return json({ error: 'Debes iniciar sesión.' }, { status: 401 });
    }
    const sesion = params.sesion;
    if (!sesion) {
      return json({ error: 'Identificador de conversación inválido.' }, { status: 400 });
    }
    const headers: Record<string, string> = { Authorization: autorizacion };
    let body: string | undefined;
    if (request.method === 'PATCH') {
      const datos = await request.json().catch(() => null);
      if (!datos || typeof datos.titulo !== 'string' || !datos.titulo.trim() || datos.titulo.trim().length > 150) {
        return json({ detail: 'El título debe tener entre 1 y 150 caracteres.' }, { status: 400 });
      }
      headers['Content-Type'] = 'application/json';
      body = JSON.stringify({ titulo: datos.titulo.trim() });
    }
    const respuesta = await fetch(`${AGNO_URL}/chats/${encodeURIComponent(sesion)}`, {
      method: request.method, headers, body
    });
    return json(await respuesta.json(), {
      status: respuesta.status,
      headers: { 'Cache-Control': 'no-store' }
    });
  } catch (error) {
    console.error('Error al gestionar la conversación:', error);
    return json({ error: 'No se pudo gestionar la conversación.' }, { status: 500 });
  }
};

export const GET = gestionarChat;
export const DELETE = gestionarChat;
export const PATCH = gestionarChat;
