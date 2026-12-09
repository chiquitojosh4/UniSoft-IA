import requests
from pgvector.psycopg import register_vector
import numpy as np

TAMANO_FRAGMENTO = 1000
SUPERPOSICION = 200
MODELO = 'nomic-embed-text'
DIMENSIONES = 768


def dividir_texto(texto):
    fragmentos = []
    inicio = 0
    while inicio < len(texto):
        fin = min(inicio + TAMANO_FRAGMENTO, len(texto))
        fragmento = texto[inicio:fin].strip()
        if fragmento:
            fragmentos.append(fragmento)
        if fin == len(texto):
            break
        inicio = fin - SUPERPOSICION
    return fragmentos


def generar_embeddings(textos, prefijo):
    respuesta = requests.post(
        'http://127.0.0.1:11434/api/embed',
        json={'model': MODELO, 'input': [prefijo + t for t in textos], 'truncate': False},
        timeout=120
    )
    respuesta.raise_for_status()
    vectores = np.asarray(respuesta.json()['embeddings'], dtype=np.float32)
    if vectores.shape != (len(textos), DIMENSIONES) or not np.isfinite(vectores).all():
        raise ValueError('Embeddings invalidos.')
    return vectores


def guardar_fragmentos(conexion, archivo_id, usuario, texto):
    fragmentos = dividir_texto(texto)
    register_vector(conexion)
    for inicio in range(0, len(fragmentos), 16):
        lote = fragmentos[inicio:inicio + 16]
        vectores = generar_embeddings(lote, 'search_document: ')
        with conexion.cursor() as cursor:
            cursor.executemany('''
                INSERT INTO public.fragmentos_documentos
                (archivo_id, usuario, numero_fragmento, contenido, embedding)
                VALUES (%s, %s, %s, %s, %s)
            ''', [(archivo_id, usuario, inicio + i + 1, texto, vector)
                  for i, (texto, vector) in enumerate(zip(lote, vectores))])
    return len(fragmentos)


def buscar_fragmentos(conexion, usuario, pregunta, archivo_id=None):
    filtro = ''' FROM public.fragmentos_documentos f
        JOIN public.archivos_estudiantes a ON a.id = f.archivo_id
        WHERE f.usuario = %s AND a.usuario = %s'''
    parametros = [usuario, usuario]
    if archivo_id is not None:
        filtro += ' AND f.archivo_id = %s'
        parametros.append(archivo_id)
    if conexion.execute('SELECT 1' + filtro + ' LIMIT 1', parametros).fetchone() is None:
        return []
    register_vector(conexion)
    vector = generar_embeddings([pregunta], 'search_query: ')[0]
    return conexion.execute('''SELECT a.nombre_original, f.numero_fragmento,
        f.contenido, 1 - (f.embedding <=> %s) AS similitud''' + filtro +
        ' ORDER BY f.embedding <=> %s LIMIT 3',
        [vector, *parametros, vector]).fetchall()
