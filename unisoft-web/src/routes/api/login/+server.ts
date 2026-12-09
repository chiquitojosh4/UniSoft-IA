import { json } from '@sveltejs/kit';
import type { RequestHandler } from './$types';

export const POST: RequestHandler = async ({ request, fetch }) => {
  let credenciales: unknown;
  try {
    credenciales = await request.json();
  } catch {
    return json({ error: 'Solicitud inválida.' }, { status: 400 });
  }

  try {
    const respuesta = await fetch('http://127.0.0.1:7777/auth/login', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(credenciales)
    });
    if (!respuesta.ok) {
      return json({ error: 'No se pudo iniciar sesión.' }, { status: respuesta.status });
    }
    const datos = await respuesta.json();
    return json({ token: datos.token, usuario: datos.usuario });
  } catch {
    return json({ error: 'El backend no está disponible.' }, { status: 502 });
  }
};