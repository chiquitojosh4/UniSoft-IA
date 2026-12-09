
import os
import sqlite3

import psycopg
from dotenv import load_dotenv

load_dotenv()

CONFIGURACION = {
    "host": os.getenv("PG_HOST"),
    "port": os.getenv("PG_PORT"),
    "dbname": os.getenv("PG_DATABASE"),
    "user": os.getenv("PG_USER"),
    "password": os.getenv("PG_PASSWORD"),
}

TABLAS = [
    ("usuarios.db", "usuarios",
     ["id", "usuario", "salt", "contrasena_hash"]),
    ("conocimientos.db", "conocimientos",
     ["id", "tema", "contenido"]),
    ("archivos.db", "archivos_estudiantes",
     ["id", "usuario", "nombre_original", "nombre_guardado",
      "extension", "tamano", "fecha_subida"]),
]


def migrar_tabla(conexion_pg, archivo, tabla, columnas):
    if not os.path.isfile(archivo):
        raise FileNotFoundError(f"No se encontro {archivo}")

    with sqlite3.connect(
        f"file:{os.path.abspath(archivo)}?mode=ro",
        uri=True
    ) as conexion_sqlite:
        nombres = ", ".join(columnas)
        registros = conexion_sqlite.execute(
            f"SELECT {nombres} FROM {tabla}"
        ).fetchall()

    marcadores = ", ".join(["%s"] * len(columnas))
    consulta = (
        f"INSERT INTO {tabla} ({nombres}) "
        f"VALUES ({marcadores}) "
        "ON CONFLICT DO NOTHING"
    )

    with conexion_pg.cursor() as cursor:
        for registro in registros:
            cursor.execute(consulta, registro)

    print(f"{tabla}: {len(registros)} registros revisados")


def main():
    with psycopg.connect(**CONFIGURACION) as conexion_pg:
        with conexion_pg.transaction():
            for archivo, tabla, columnas in TABLAS:
                migrar_tabla(
                    conexion_pg, archivo, tabla, columnas
                )

            with conexion_pg.cursor() as cursor:
                for tabla in ["usuarios", "conocimientos"]:
                    cursor.execute(
                        "SELECT setval("
                        "pg_get_serial_sequence(%s, 'id'), "
                        "COALESCE((SELECT MAX(id) FROM "
                        + tabla + "), 1), "
                        "(SELECT COUNT(*) > 0 FROM "
                        + tabla + "))",
                        (tabla,)
                    )

    print("\nMigracion completada correctamente.")


if __name__ == "__main__":
    main()
