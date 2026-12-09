
import os

from dotenv import load_dotenv
from sqlalchemy.engine import URL
from sqlalchemy import inspect
from agno.db.postgres import PostgresDb

load_dotenv()

url = URL.create(
    drivername="postgresql+psycopg",
    username=os.getenv("PG_USER"),
    password=os.getenv("PG_PASSWORD"),
    host=os.getenv("PG_HOST", "localhost"),
    port=int(os.getenv("PG_PORT", "5432")),
    database=os.getenv("PG_DATABASE"),
)

db = PostgresDb(
    db_url=url.render_as_string(hide_password=False)
)

print("Preparando tablas de Agno...")

# Crear tablas utilizando los nombres y tipos
# definidos por la propia version instalada.
for nombre, tipo in [
    (db.session_table_name, "sessions"),
    (db.runs_table_name, "runs"),
]:
    db._get_or_create_table(
        table_name=nombre,
        table_type=tipo,
        create_table_if_not_found=True
    )

inspector = inspect(db.db_engine)

print("\nTablas disponibles:")
for tabla in sorted(inspector.get_table_names()):
    print("-", tabla)

print("\nPreparacion finalizada.")
