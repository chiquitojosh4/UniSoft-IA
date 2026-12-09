
import { json } from '@sveltejs/kit';
import type { RequestHandler } from './$types';

const AGNO_URL = 'http://127.0.0.1:7777';

export const GET: RequestHandler = async ({
  params,
  request,
  fetch
}) => {
  const autorizacion = request.headers.get('Authorization');

  if (!autorizacion?.startsWith('Bearer ')) {
    return json(
      { error: 'Debes iniciar sesión para consultar archivos.' },
      { status: 401 }
    );
  }

  const identificador = params.identificador;

  if (!identificador) {
    return json(
      { error: 'Identificador de archivo inválido.' },
      { status: 400 }
    );
  }

  try {
    const respuesta = await fetch(
      `${AGNO_URL}/archivos/contenido/${encodeURIComponent(identificador)}`,
      {
        method: 'GET',
        headers: {
          Authorization: autorizacion
        }
      }
    );

    const datos = await respuesta.json();

    if (!respuesta.ok) {
      return json(
        {
          error: datos.detail ?? 'No se pudo recuperar el archivo.'
        },
        { status: respuesta.status }
      );
    }

    return json(datos);
  } catch (error) {
    console.error('Error al consultar archivo:', error);

    return json(
      { error: 'No se pudo conectar con el backend de UniSoft.' },
      { status: 502 }
    );
  }
};
