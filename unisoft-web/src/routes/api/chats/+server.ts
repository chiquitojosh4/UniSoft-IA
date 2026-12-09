
import { json } from '@sveltejs/kit';
import type { RequestHandler } from './$types';

const AGNO_URL = 'http://127.0.0.1:7777';

export const GET: RequestHandler = async ({ request, fetch }) => {
  try {
    const autorizacion = request.headers.get('Authorization');

    if (!autorizacion?.startsWith('Bearer ')) {
      return json(
        { error: 'Debes iniciar sesión.' },
        { status: 401 }
      );
    }

    const respuesta = await fetch(`${AGNO_URL}/chats`, {
      method: 'GET',
      headers: {
        Authorization: autorizacion
      }
    });

    const datos = await respuesta.json();

    return json(datos, {
      status: respuesta.status,
      headers: {
        'Cache-Control': 'no-store'
      }
    });

  } catch (error) {
    console.error('Error al recuperar los chats:', error);

    return json(
      { error: 'No se pudo recuperar el historial.' },
      { status: 500 }
    );
  }
};
