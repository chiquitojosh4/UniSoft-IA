import { json } from '@sveltejs/kit';
import type { RequestHandler } from './$types';

export const POST: RequestHandler = async ({ request, fetch }) => {
  try {
    const datos = await request.json();
    const respuesta = await fetch('http://127.0.0.1:7777/auth/register', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(datos)
    });
    return json(await respuesta.json(), { status: respuesta.status });
  } catch {
    return json({ detail: 'No se pudo conectar con el servidor.' }, { status: 502 });
  }
};
