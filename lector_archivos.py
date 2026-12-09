
from pathlib import Path
from io import BytesIO
import csv

from pypdf import PdfReader
from docx import Document


EXTENSIONES_PERMITIDAS = {".pdf", ".docx", ".txt", ".py", ".csv"}
TAMANO_MAXIMO = 5 * 1024 * 1024
MAX_CARACTERES = 12000


def leer_archivo(nombre_archivo: str, contenido: bytes) -> str:
    extension = Path(nombre_archivo).suffix.lower()

    if extension not in EXTENSIONES_PERMITIDAS:
        raise ValueError("Formato de archivo no permitido.")

    if not contenido:
        raise ValueError("El archivo esta vacio.")

    if len(contenido) > TAMANO_MAXIMO:
        raise ValueError("El archivo supera el limite de 5 MB.")

    if extension == ".pdf":
        lector = PdfReader(BytesIO(contenido))
        texto = "\n".join(
            pagina.extract_text() or ""
            for pagina in lector.pages
        )

    elif extension == ".docx":
        documento = Document(BytesIO(contenido))
        texto = "\n".join(
            parrafo.text
            for parrafo in documento.paragraphs
        )

        for tabla in documento.tables:
            for fila in tabla.rows:
                texto += "\n" + " | ".join(
                    celda.text for celda in fila.cells
                )

    elif extension == ".csv":
        contenido_texto = contenido.decode("utf-8-sig")
        filas = csv.reader(contenido_texto.splitlines())
        texto = "\n".join(
            " | ".join(fila)
            for fila in filas
        )

    else:
        texto = contenido.decode("utf-8-sig")

    texto = texto.strip()

    if not texto:
        raise ValueError(
            "No se pudo extraer texto del archivo."
        )

    return texto[:MAX_CARACTERES]
