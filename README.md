# UniSoft IA — Práctica #2

Tutor universitario especializado en Ingeniería de Software, desarrollado con Agno, AgentOS y una interfaz propia en SvelteKit.

## Funcionalidades

- Registro e inicio de sesión de estudiantes mediante API REST.
- Creación, listado, recuperación, renombrado y eliminación de conversaciones.
- Historial persistente en PostgreSQL y acceso restringido al propietario.
- Carga de documentos desde la interfaz y recuperación semántica con PgVector.
- Búsqueda web, scraping y consulta de conocimientos especializados.
- Documentación interactiva de la API mediante Swagger.

## 1. Requisitos

Versiones utilizadas en el entorno de desarrollo:

| Componente | Versión |
|---|---|
| Python | 3.13.16 |
| Node.js | 24.18.0 |
| npm | 11.16.0 |
| PostgreSQL | 18.4 |
| Ollama | 0.40.21 |
| Agno | 3.1.7 |

Instalar PostgreSQL y la extensión pgvector compatible con su versión del servidor. En Windows, si no se dispone de un paquete compatible, compilar pgvector siguiendo las instrucciones de su repositorio oficial: https://github.com/pgvector/pgvector#windows. El paquete Python `pgvector` no instala la extensión del servidor.

## 2. Preparar el backend (PowerShell)

Abrir una terminal en la carpeta raíz del repositorio:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python -m pip check
```

## 3. Configurar PostgreSQL

Crear una base de datos nueva desde pgAdmin, por ejemplo `unisoft_db`. En Query Tool, conectado a esa base, ejecutar con un usuario autorizado:

```sql
CREATE EXTENSION IF NOT EXISTS vector;
```

Copiar el archivo de configuración de ejemplo:

```powershell
Copy-Item .env.example .env
```

Editar `.env` con las credenciales de la instalación local:

```dotenv
PG_HOST=localhost
PG_PORT=5432
PG_DATABASE=unisoft_db
PG_USER=postgres
PG_PASSWORD=TU_CONTRASENA
```

El usuario de PostgreSQL debe tener permisos para crear los esquemas y tablas requeridos. No publicar `.env` ni utilizar credenciales de otras instalaciones.

Ejecutar:

```powershell
python instalar_base_datos.py
```

El instalador prepara los conocimientos y las tablas de la aplicación y Agno. No es necesario ejecutar los scripts históricos de migración desde SQLite para una instalación nueva.

Tablas esperadas: `public.usuarios`, `public.conocimientos`, `public.archivos_estudiantes`, `public.fragmentos_documentos`, `public.chats_estudiantes`, `ai.agno_sessions` y `ai.agno_runs`.

## 4. Preparar Ollama

Con Ollama instalado y su servicio activo:

```powershell
ollama pull qwen2.5:1.5b
ollama pull nomic-embed-text
ollama list
```

El servicio local utiliza el puerto 11434. Si no está activo, iniciarlo con `ollama serve` en otra terminal.

## 5. Ejecutar la aplicación

Terminal 1, desde la raíz y con el entorno virtual activo:

```powershell
python backend.py
```

Backend: http://localhost:7777

Swagger: http://localhost:7777/docs

Terminal 2, desde la raíz del repositorio:

```powershell
cd unisoft-web
npm ci
npm run dev
```

Interfaz: http://localhost:5173 (o la dirección indicada por Vite).

Registrar una cuenta nueva desde la interfaz e iniciar sesión. No se requieren las cuentas privadas utilizadas durante el desarrollo.

## 6. API REST

| Método | Ruta | Función |
|---|---|---|
| POST | `/auth/register` | Registrar estudiante |
| POST | `/auth/login` | Autenticar estudiante |
| GET | `/auth/me` | Consultar usuario autenticado |
| POST | `/auth/logout` | Invalidar token |
| POST | `/agents/unisoft-ia/runs` | Ejecutar agente |
| GET | `/chats` | Listar conversaciones propias |
| GET | `/chats/{sesion}` | Recuperar historial propio |
| PATCH | `/chats/{sesion}` | Renombrar conversación propia |
| DELETE | `/chats/{sesion}` | Eliminar conversación propia |
| POST | `/archivos/subir` | Subir e indexar documento |
| GET | `/archivos/contenido/{identificador}` | Consultar documento propio |

Las rutas protegidas utilizan `Authorization: Bearer <token>`. Los tokens tienen una duración de ocho horas y se invalidan al reiniciar el backend. La interfaz usa rutas proxy de SvelteKit. Las rutas nativas de agentes y sesiones están restringidas, excepto la ejecución controlada del agente; Swagger permite explorar su documentación.

## 7. Base vectorial

- Modelo: `nomic-embed-text`.
- Dimensión: 768.
- Fragmentos: hasta 1000 caracteres.
- Superposición: 200 caracteres antes del recorte de espacios.
- Lotes de embeddings: hasta 16 fragmentos.
- Recuperación: hasta tres fragmentos ordenados por distancia coseno.
- Filtrado por propietario del documento y del fragmento.
- Tamaño máximo de archivo: 5 MB.

Los documentos se almacenan localmente en `uploads/` y sus metadatos y embeddings en PostgreSQL. La recuperación no requiere volver a subir un documento ya indexado.

## 8. Pruebas reproducibles

1. Registrar dos usuarios distintos e iniciar sesión.
2. Crear una conversación, enviar una pregunta, recargar la interfaz y recuperar el historial.
3. Renombrar y eliminar una conversación de prueba propia.
4. Subir `prueba_vectorial.txt` y preguntar por el presupuesto del proyecto Aurora (4800 dólares).
5. Subir `prueba_chunking.txt` y preguntar por el código del proyecto Orion (ORION-9631).
6. Iniciar sesión con otro usuario y verificar que no recupera los documentos privados anteriores.
7. Solicitar una búsqueda web sobre Scrum, un resumen de https://scrumguides.org/ y una explicación de requisitos funcionales y no funcionales.
8. Verificar respuestas 401 sin token o con token inválido, 200 con token válido en `/auth/me`, 404 al consultar, renombrar o eliminar conversaciones ajenas y 403 al consultar `/sessions` con token válido.

Consulta de verificación en pgAdmin:

```sql
SELECT archivo_id, numero_fragmento, length(contenido) AS caracteres,
       vector_dims(embedding) AS dimensiones
FROM public.fragmentos_documentos
ORDER BY archivo_id, numero_fragmento;
```

## 9. Limitaciones y estado de verificación

El modelo local puede producir respuestas imprecisas; se debe contrastar la información recuperada. La búsqueda web depende de servicios externos y conexión a internet. El sistema se ha probado en un entorno local de desarrollo, no como despliegue público. El instalador se ha ejecutado correctamente sobre la base existente; la instalación completa sobre una base vacía aún debe verificarse.

## 10. Privacidad

No incluir en GitHub archivos `.env`, entornos virtuales, documentos privados, bases de datos locales ni credenciales. Los documentos de prueba incluidos son ejemplos ficticios.


## Verificación de instalación desde cero

Se realizó una instalación independiente utilizando
la base de datos unisoft_prueba.

Resultados satisfactorios:

- Creación de las siete tablas necesarias.
- Activación de PgVector 0.8.1.
- Carga de los 22 temas de conocimientos.
- Registro y autenticación de usuarios nuevos.
- Generación de respuestas.
- Persistencia y gestión del historial.
- Carga de documentos y generación de embeddings.
- Recuperación vectorial sin volver a adjuntar archivos.
- Restauración de la base de datos original.

Todas las pruebas anteriores fueron superadas.