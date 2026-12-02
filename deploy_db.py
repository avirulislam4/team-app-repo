import csv
import os

import psycopg2
from dotenv import load_dotenv

load_dotenv()

DATA_DIR = os.path.join("database", "database")

# Load order follows foreign keys. Integer columns are cast; blanks become NULL.
TABLES = [
    (
        "productions",
        "productions.csv",
        [
            "production_id",
            "respondent_id",
            "production_name",
            "respondent_role",
            "production_type",
            "shoot_days",
            "hours_per_day",
            "total_shoot_hours",
        ],
        {"production_id", "shoot_days", "hours_per_day", "total_shoot_hours"},
        "production_id",
    ),
    (
        "sourcing_methods",
        "sourcing_methods.csv",
        ["method_id", "method_name"],
        {"method_id"},
        "method_id",
    ),
    (
        "role_hires",
        "role_hires.csv",
        [
            "hire_id",
            "production_id",
            "role_hired",
            "ease_of_finding",
            "performance_rating",
            "would_hire_again",
            "flaked_last_minute",
        ],
        {"hire_id", "production_id", "ease_of_finding", "performance_rating"},
        "hire_id",
    ),
    (
        "hire_sourcing_methods",
        "hire_sourcing_methods.csv",
        ["hire_id", "method_id"],
        {"hire_id", "method_id"},
        None,
    ),
]


def load_csv(cur, table, filename, columns, int_columns):
    path = os.path.join(DATA_DIR, filename)
    with open(path, newline="", encoding="utf-8-sig") as f:
        reader = csv.DictReader(f)
        rows = []
        for row in reader:
            values = []
            for col in columns:
                raw = (row.get(col) or "").strip()
                if raw == "":
                    values.append(None)
                elif col in int_columns:
                    values.append(int(raw))
                else:
                    values.append(raw)
            rows.append(tuple(values))

    if not rows:
        return 0

    placeholders = ", ".join(["%s"] * len(columns))
    col_sql = ", ".join(columns)
    cur.executemany(
        f"INSERT INTO {table} ({col_sql}) VALUES ({placeholders})",
        rows,
    )
    return len(rows)


def reset_sequence(cur, table, column):
    cur.execute(
        f"""
        SELECT setval(
            pg_get_serial_sequence('{table}', '{column}'),
            COALESCE((SELECT MAX({column}) FROM {table}), 1),
            true
        )
        """
    )


def deploy():
    db_url = os.getenv("DATABASE_URL")
    if not db_url:
        print("Error: DATABASE_URL missing from .env")
        return

    for _table, filename, _columns, _int_columns, _seq in TABLES:
        path = os.path.join(DATA_DIR, filename)
        if not os.path.exists(path):
            print(f"Error: {path} not found.")
            return

    conn = psycopg2.connect(db_url)
    cur = conn.cursor()

    try:
        # schema.sql drops and recreates every table, so a rerun cannot duplicate rows.
        with open("schema.sql", "r") as f:
            cur.execute(f.read())

        for table, filename, columns, int_columns, sequence_column in TABLES:
            loaded = load_csv(cur, table, filename, columns, int_columns)
            if sequence_column:
                reset_sequence(cur, table, sequence_column)
            print(f"Loaded {loaded} rows into {table}.")

        conn.commit()

        print("Final row counts:")
        for table, _filename, _columns, _int_columns, _seq in TABLES:
            cur.execute(f"SELECT COUNT(*) FROM {table};")
            print(f"  {table}: {cur.fetchone()[0]}")
    except Exception:
        conn.rollback()
        raise
    finally:
        cur.close()
        conn.close()


if __name__ == "__main__":
    deploy()
