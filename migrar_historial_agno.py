
import os
import json
import sqlite3
from pathlib import Path

import psycopg
from psycopg.types.json import Jsonb
from dotenv import load_dotenv

CARPETA = Path(__file__).resolve().parent
load_dotenv(CARPETA / ".env")

ORIGEN = CARPETA / "sesiones_respaldo_migracion.db"

TABLAS = {
    "agno_sessions": [
        "session_id", "session_type", "agent_id",
        "team_id", "workflow_id", "user_id",
        "session_data", "agent_data", "team_data",
        "workflow_data", "metadata", "summary",
        "created_at", "updated_at"
    ],
    "agno_runs": [
        "run_id", "session_id", "run_type",
        "agent_id", "team_id", "workflow_id",
        "user_id", "parent_run_id", "status",
        "run_index", "run_data",
        "created_at", "updated_at"
    ]
}

COLUMNAS_JSON = {
    "session_data", "agent_data", "team_data",
    "workflow_data", "metadata", "summary",
    "run_data"
}


def preparar_registro(columnas, registro):
    valores = []

    for columna, valor in zip(columnas, registro):
        if columna in COLUMNAS_JSON and valor is not None:
            if isinstance(valor, (str, bytes)):
                valor = json.loads(valor)

            valor = Jsonb(valor)

        valores.append(valor)

    return valores


def main():
    if not ORIGEN.is_file():
        raise FileNotFoundError(
            "No se encontro el respaldo de sesiones."
        )

    configuracion = {
        "host": os.getenv("PG_HOST"),
        "port": os.getenv("PG_PORT", "5432"),
        "dbname": os.getenv("PG_DATABASE"),
        "user": os.getenv("PG_USER"),
        "password": os.getenv("PG_PASSWORD")
    }

    with sqlite3.connect(
        f"file:{ORIGEN.as_posix()}?mode=ro",
        uri=True
    ) as sqlite, psycopg.connect(**configuracion) as pg:

        if configuracion["dbname"] != "unisoft_db":
            raise ValueError(
                "La base de destino no es unisoft_db."
            )

        # La transaccion completa se confirma
        # solo cuando todas las comprobaciones pasan.
        with pg.transaction():
            with pg.cursor() as cursor:

                for tabla, columnas in TABLAS.items():
                    cursor.execute(
                        f"SELECT COUNT(*) FROM ai.{tabla}"
                    )

                    if cursor.fetchone()[0] != 0:
                        raise RuntimeError(
                            f"ai.{tabla} ya contiene registros. "
                            "Se cancela para evitar duplicados."
                        )

                    nombres = ", ".join(columnas)
                    marcadores = ", ".join(
                        ["%s"] * len(columnas)
                    )

                    registros = sqlite.execute(
                        f"SELECT {nombres} FROM {tabla}"
                    ).fetchall()

                    consulta = (
                        f"INSERT INTO ai.{tabla} ({nombres}) "
                        f"VALUES ({marcadores})"
                    )

                    for registro in registros:
                        cursor.execute(
                            consulta,
                            preparar_registro(
                                columnas, registro
                            )
                        )

                    cursor.execute(
                        f"SELECT COUNT(*) FROM ai.{tabla}"
                    )

                    cantidad_pg = cursor.fetchone()[0]

                    if cantidad_pg != len(registros):
                        raise RuntimeError(
                            f"Error de verificacion en {tabla}"
                        )

                    print(
                        f"{tabla}: {cantidad_pg} "
                        "registros verificados"
                    )

    print("\nMigracion del historial completada.")


if __name__ == "__main__":
    main()
