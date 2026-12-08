"""
03_load_postgres.py
-------------------
Loads the clean tables into PostgreSQL.

Steps
  1. Create the database lastmile_analytics (if it does not exist)
  2. Run sql/01_schema.sql              -> schema "bi" with 10 tables
  3. Load every CSV from data/clean/     -> fast bulk load with COPY
  4. Run sql/02_indexes_and_views.sql   -> date keys, indexes, views
     Run sql/04_powerbi_prep.sql         -> city coordinates, attempt summary for Power BI
  5. Print row counts to confirm the load

Connection settings come from environment variables, with these defaults:
    PGHOST=localhost  PGPORT=5432  PGUSER=postgres  PGDATABASE=lastmile_analytics
If PGPASSWORD is not set, the script asks for the password.

This project uses fictional data generated with Python.
It does not contain any real company data.

Usage:
    python scripts/03_load_postgres.py
"""

import csv
import getpass
import os
import time
from pathlib import Path

import psycopg2
from psycopg2 import sql

ROOT = Path(__file__).resolve().parents[1]
CLEAN = ROOT / "data" / "clean"
SQL_DIR = ROOT / "sql"

HOST = os.getenv("PGHOST", "localhost")
PORT = os.getenv("PGPORT", "5432")
USER = os.getenv("PGUSER", "postgres")
DBNAME = os.getenv("PGDATABASE", "lastmile_analytics")

# Load order matters: dimensions before facts (foreign keys)
TABLES = [
    "dim_date", "dim_city", "dim_station", "dim_merchant", "dim_vendor",
    "dim_driver", "dim_failure_reason",
    "fact_shipment", "fact_delivery_attempt", "fact_cod_settlement",
]


def connect(dbname, password):
    return psycopg2.connect(host=HOST, port=PORT, user=USER, password=password, dbname=dbname)


def create_database(password):
    conn = connect("postgres", password)
    conn.autocommit = True
    with conn.cursor() as cur:
        cur.execute("SELECT 1 FROM pg_database WHERE datname = %s", (DBNAME,))
        if cur.fetchone():
            print(f"Database {DBNAME} already exists - tables will be rebuilt")
        else:
            cur.execute(sql.SQL("CREATE DATABASE {}").format(sql.Identifier(DBNAME)))
            print(f"Created database {DBNAME}")
    conn.close()


def run_sql_file(conn, path):
    print(f"Running {path.name}...")
    with conn.cursor() as cur:
        cur.execute(path.read_text(encoding="utf-8"))
    conn.commit()


def load_table(conn, table):
    path = CLEAN / f"{table}.csv"
    with open(path, encoding="utf-8", newline="") as f:
        columns = next(csv.reader(f))
        f.seek(0)
        copy_sql = sql.SQL("COPY bi.{} ({}) FROM STDIN WITH (FORMAT csv, HEADER true, NULL '')").format(
            sql.Identifier(table), sql.SQL(", ").join(map(sql.Identifier, columns)))
        start = time.time()
        with conn.cursor() as cur:
            cur.copy_expert(copy_sql.as_string(conn), f)
    conn.commit()
    print(f"  {table:<24} loaded in {time.time() - start:5.1f}s")


def main():
    password = os.getenv("PGPASSWORD") or getpass.getpass(f"PostgreSQL password for user {USER}: ")

    create_database(password)
    conn = connect(DBNAME, password)

    run_sql_file(conn, SQL_DIR / "01_schema.sql")

    print("Loading tables...")
    for table in TABLES:
        load_table(conn, table)

    run_sql_file(conn, SQL_DIR / "02_indexes_and_views.sql")
    run_sql_file(conn, SQL_DIR / "04_powerbi_prep.sql")

    print("\nRow counts in PostgreSQL:")
    with conn.cursor() as cur:
        for table in TABLES:
            cur.execute(sql.SQL("SELECT COUNT(*) FROM bi.{}").format(sql.Identifier(table)))
            print(f"  bi.{table:<24} {cur.fetchone()[0]:>12,}")
    conn.close()
    print("\nDone. Open pgAdmin -> Databases -> lastmile_analytics -> Schemas -> bi -> Tables")


if __name__ == "__main__":
    main()
