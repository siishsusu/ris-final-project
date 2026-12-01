import csv
import hashlib
import os
import re
from pathlib import Path

import psycopg
from psycopg import sql
from psycopg.conninfo import make_conninfo


BASE_DIR = Path(__file__).resolve().parent
ROOT_DIR = BASE_DIR.parent

SCHEMA_PATH = BASE_DIR / "schema.sql"
MIGRATIONS_DIR = BASE_DIR / "migrations"

OUTPUT_DIR = ROOT_DIR / "data_generation" / "output"
DEMAND_EVENTS_CSV = OUTPUT_DIR / "demand_events.csv"

MIGRATION_FILENAME_PATTERN = re.compile(
    r"^\d{3}_[a-z0-9_]+$"
)

BASE_CSV_FILES = {
    "books": OUTPUT_DIR / "books.csv",
    "locations": OUTPUT_DIR / "locations.csv",
    "inventory": OUTPUT_DIR / "inventory.csv",
}

ALL_CSV_FILES = [
    OUTPUT_DIR / "books.csv",
    OUTPUT_DIR / "locations.csv",
    OUTPUT_DIR / "inventory.csv",
    OUTPUT_DIR / "e3_hot_sku.csv",
    OUTPUT_DIR / "overload_mixed.csv",
    DEMAND_EVENTS_CSV
]


# ============================================================
# PostgreSQL roles and database
# ============================================================

def ensure_role(conn, name, password, replication=False):

    role_exists = conn.execute(
        "SELECT 1 FROM pg_roles WHERE rolname = %s",
        (name,)
    ).fetchone()

    replication_option = (
        sql.SQL("REPLICATION")
        if replication
        else sql.SQL("NOREPLICATION")
    )

    if role_exists:

        query = sql.SQL(
            "ALTER ROLE {} WITH LOGIN {} PASSWORD {}"
        ).format(
            sql.Identifier(name),
            replication_option,
            sql.Literal(password)
        )

    else:

        query = sql.SQL(
            "CREATE ROLE {} WITH LOGIN {} PASSWORD {}"
        ).format(
            sql.Identifier(name),
            replication_option,
            sql.Literal(password)
        )

    conn.execute(query)


def ensure_database(conn, database, owner):

    database_exists = conn.execute(
        "SELECT 1 FROM pg_database WHERE datname = %s",
        (database,)
    ).fetchone()

    if database_exists:
        print(f"Database '{database}' already exists.")
        return

    query = sql.SQL(
        "CREATE DATABASE {} OWNER {}"
    ).format(
        sql.Identifier(database),
        sql.Identifier(owner)
    )

    conn.execute(query)

    print(f"Database '{database}' created.")


# ============================================================
# Base schema
# ============================================================

def apply_schema(database_url):

    if not SCHEMA_PATH.exists():
        raise FileNotFoundError(
            f"Schema file not found: {SCHEMA_PATH}"
        )

    schema = SCHEMA_PATH.read_text(
        encoding="utf-8"
    )

    with psycopg.connect(
        database_url,
        autocommit=True
    ) as conn:

        conn.execute(
            schema,
            prepare=False
        )

    print("Base database schema applied.")



# ============================================================
# CSV validation
# ============================================================

EXPECTED_CSV_HEADERS = {
    "books.csv": [
        "id",
        "isbn",
        "title",
        "author",
        "category",
        "publication_year"
    ],
    "locations.csv": [
        "id",
        "code",
        "name",
        "kind",
        "city"
    ],
    "inventory.csv": [
        "location_id",
        "book_id",
        "qty"
    ],
    "demand_events.csv": [
    "id",
    "store_id",
    "book_id",
    "qty",
    "occurred_at"
]
}


def validate_csv_file(csv_path):

    if not csv_path.exists():
        raise FileNotFoundError(
            f"CSV file not found: {csv_path}"
        )

    with csv_path.open(
        "r",
        encoding="utf-8",
        newline=""
    ) as source:

        reader = csv.reader(source)

        header = next(reader, None)

        if not header:
            raise ValueError(
                f"CSV file is empty or has no header: {csv_path.name}"
            )

        if any(not column.strip() for column in header):
            raise ValueError(
                f"CSV contains an empty column name: {csv_path.name}"
            )

        if len(header) != len(set(header)):
            raise ValueError(
                f"CSV contains duplicate column names: {csv_path.name}"
            )

        expected_header = EXPECTED_CSV_HEADERS.get(
            csv_path.name
        )

        if expected_header is not None and header != expected_header:
            raise ValueError(
                f"Invalid CSV header in {csv_path.name}. "
                f"Expected: {expected_header}. "
                f"Found: {header}"
            )

        row_count = 0

        for row in reader:

            if len(row) != len(header):
                raise ValueError(
                    f"Invalid row width in {csv_path.name}, "
                    f"row {row_count + 2}: "
                    f"expected {len(header)} columns, "
                    f"found {len(row)}"
                )

            row_count += 1

    return row_count


def ensure_csv_data():

    missing_files = []

    for path in ALL_CSV_FILES:

        if not path.exists():
            missing_files.append(path.name)

    if missing_files:

        print("-----------------------------------")
        print("ERROR: Required CSV files are missing.")

        for filename in missing_files:
            print(f"  - {filename}")

        raise FileNotFoundError(
            "Initial CSV dataset is incomplete. "
            "Generate the dataset explicitly before database initialization."
        )

    print("-----------------------------------")
    print("Validating generated CSV files.")

    for path in ALL_CSV_FILES:

        row_count = validate_csv_file(path)

        print(
            f"{path.name}: {row_count} data rows, valid structure."
        )

        if row_count == 0:
            raise ValueError(
                f"CSV file contains no data rows: {path.name}"
            )

    print("All generated CSV files are valid.")


def count_csv_rows(csv_path):

    if not csv_path.exists():
        raise FileNotFoundError(
            f"CSV file not found: {csv_path}"
        )

    with csv_path.open(
        "r",
        encoding="utf-8",
        newline=""
    ) as source:

        reader = csv.reader(source)

        header = next(reader, None)

        if header is None:
            return 0

        count = 0

        for row in reader:
            count += 1

    return count


# ============================================================
# CSV import
# ============================================================

def copy_csv(conn, table, columns, csv_path):

    if not csv_path.exists():
        raise FileNotFoundError(
            f"CSV file not found: {csv_path}"
        )

    column_sql = sql.SQL(", ").join(
        sql.Identifier(column)
        for column in columns
    )

    copy_query = sql.SQL(
        "COPY {} ({}) FROM STDIN WITH (FORMAT CSV, HEADER TRUE)"
    ).format(
        sql.Identifier(table),
        column_sql
    )

    with csv_path.open(
        "r",
        encoding="utf-8",
        newline=""
    ) as source:

        with conn.cursor() as cursor:

            with cursor.copy(copy_query) as copy:

                while True:

                    chunk = source.read(1024 * 1024)

                    if not chunk:
                        break

                    copy.write(chunk)

    print(f"Loaded {csv_path.name} into {table}.")


def seed_demand_events(database_url):

    print("-----------------------------------")
    print("Loading historical demand events.")

    with psycopg.connect(database_url) as conn:

        conn.execute("""
            CREATE TEMP TABLE demand_events_import (
                id BIGINT PRIMARY KEY,
                store_id BIGINT NOT NULL,
                book_id BIGINT NOT NULL,
                qty INTEGER NOT NULL,
                occurred_at TIMESTAMPTZ NOT NULL
            ) ON COMMIT DROP
        """)

        copy_csv(
            conn,
            "demand_events_import",
            [
                "id",
                "store_id",
                "book_id",
                "qty",
                "occurred_at"
            ],
            DEMAND_EVENTS_CSV
        )

        expected_count = conn.execute(
            "SELECT COUNT(*) FROM demand_events_import"
        ).fetchone()[0]

        current_count = conn.execute(
            "SELECT COUNT(*) FROM demand_events"
        ).fetchone()[0]

        if current_count == 0:

            conn.execute("""
                INSERT INTO demand_events (
                    id,
                    store_id,
                    book_id,
                    qty,
                    occurred_at
                )
                SELECT
                    id,
                    store_id,
                    book_id,
                    qty,
                    occurred_at
                FROM demand_events_import
                ORDER BY id
            """)

            conn.execute("""
                SELECT setval(
                    pg_get_serial_sequence(
                        'demand_events',
                        'id'
                    ),
                    GREATEST(COALESCE(MAX(id), 1), 1),
                    COUNT(*) > 0
                )
                FROM demand_events
            """)

            conn.execute("ANALYZE demand_events")

            print(
                f"Loaded {expected_count} historical demand events."
            )

            return

        differences_exist = conn.execute("""
            WITH expected_minus_actual AS (
                SELECT id, store_id, book_id, qty, occurred_at
                FROM demand_events_import

                EXCEPT

                SELECT id, store_id, book_id, qty, occurred_at
                FROM demand_events
            ),
            actual_minus_expected AS (
                SELECT id, store_id, book_id, qty, occurred_at
                FROM demand_events

                EXCEPT

                SELECT id, store_id, book_id, qty, occurred_at
                FROM demand_events_import
            )
            SELECT EXISTS (
                SELECT 1 FROM expected_minus_actual
                UNION ALL
                SELECT 1 FROM actual_minus_expected
            )
        """).fetchone()[0]

        if current_count == expected_count and not differences_exist:

            print(
                f"All {current_count} demand events already exist. "
                "Import skipped."
            )

            return

        raise RuntimeError(
            "Existing demand_events do not match the generated CSV. "
            f"Database rows: {current_count}; "
            f"CSV rows: {expected_count}. "
            "No existing demand events were modified."
        )


def set_base_sequences(conn):

    conn.execute("""
        SELECT setval(
            pg_get_serial_sequence('books', 'id'),
            GREATEST(COALESCE(MAX(id), 1), 1),
            COUNT(*) > 0
        )
        FROM books
    """)

    conn.execute("""
        SELECT setval(
            pg_get_serial_sequence('locations', 'id'),
            GREATEST(COALESCE(MAX(id), 1), 1),
            COUNT(*) > 0
        )
        FROM locations
    """)


def get_base_counts(conn):

    counts = {}

    counts["books"] = conn.execute(
        "SELECT COUNT(*) FROM books"
    ).fetchone()[0]

    counts["locations"] = conn.execute(
        "SELECT COUNT(*) FROM locations"
    ).fetchone()[0]

    counts["inventory"] = conn.execute(
        "SELECT COUNT(*) FROM inventory"
    ).fetchone()[0]

    return counts


def seed_database(database_url):

    expected_counts = {}

    for table, path in BASE_CSV_FILES.items():
        expected_counts[table] = count_csv_rows(path)

    print("-----------------------------------")
    print("Expected initial data:")

    for table, count in expected_counts.items():
        print(f"{table}: {count}")

    with psycopg.connect(database_url) as conn:

        current_counts = get_base_counts(conn)

        print("-----------------------------------")
        print("Current database data:")

        for table, count in current_counts.items():
            print(f"{table}: {count}")

        database_is_empty = (
            current_counts["books"] == 0
            and current_counts["locations"] == 0
            and current_counts["inventory"] == 0
        )

        if database_is_empty:

            print("-----------------------------------")
            print("Database is empty. Importing initial data.")

            copy_csv(
                conn,
                "books",
                [
                    "id",
                    "isbn",
                    "title",
                    "author",
                    "category",
                    "publication_year"
                ],
                BASE_CSV_FILES["books"]
            )

            copy_csv(
                conn,
                "locations",
                [
                    "id",
                    "code",
                    "name",
                    "kind",
                    "city"
                ],
                BASE_CSV_FILES["locations"]
            )

            copy_csv(
                conn,
                "inventory",
                [
                    "location_id",
                    "book_id",
                    "qty"
                ],
                BASE_CSV_FILES["inventory"]
            )

            set_base_sequences(conn)

            conn.execute("ANALYZE books")
            conn.execute("ANALYZE locations")
            conn.execute("ANALYZE inventory")

            print("Initial database data loaded.")

            return

        # Existing database must not be overwritten.
        # Check that all expected base records are present.

        incomplete_tables = []

        for table, expected_count in expected_counts.items():

            actual_count = current_counts[table]

            if actual_count < expected_count:

                incomplete_tables.append(
                    (
                        table,
                        actual_count,
                        expected_count
                    )
                )

        if incomplete_tables:

            print("-----------------------------------")
            print("ERROR: Existing database is incomplete.")

            for table, actual, expected in incomplete_tables:

                print(
                    f"{table}: found {actual}, "
                    f"expected at least {expected}"
                )

            raise RuntimeError(
                "Initial data integrity check failed. "
                "No existing data was modified."
            )

        print("-----------------------------------")
        print("Initial data already exists.")
        print("Import skipped. Existing data preserved.")


# ============================================================
# Database migrations
# ============================================================

def calculate_file_checksum(path):

    content = path.read_bytes()

    return hashlib.sha256(content).hexdigest()


def get_migration_files():

    if not MIGRATIONS_DIR.exists():
        raise FileNotFoundError(
            f"Migrations directory not found: {MIGRATIONS_DIR}"
        )

    migration_files = sorted(
        MIGRATIONS_DIR.glob("*.sql")
    )

    if not migration_files:
        raise RuntimeError(
            f"No migration files found in {MIGRATIONS_DIR}"
        )

    versions = set()

    for path in migration_files:

        version = path.stem

        if not MIGRATION_FILENAME_PATTERN.fullmatch(version):

            raise ValueError(
                f"Invalid migration filename: {path.name}. "
                "Expected format: NNN_description.sql"
            )

        if version in versions:
            raise RuntimeError(
                f"Duplicate migration version: {version}"
            )

        versions.add(version)

    return migration_files


def apply_migrations(database_url):

    migration_files = get_migration_files()

    with psycopg.connect(database_url) as conn:

        # Serialize concurrent initialization processes.
        conn.execute("""
            SELECT pg_advisory_xact_lock(
                hashtextextended('bookflow:schema_migrations', 0)
            )
        """)

        conn.execute("""
            CREATE TABLE IF NOT EXISTS schema_migrations (
                version TEXT PRIMARY KEY,
                checksum CHAR(64) NOT NULL,
                applied_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
            )
        """)

        applied_rows = conn.execute("""
            SELECT version, checksum
            FROM schema_migrations
        """).fetchall()

        applied_migrations = {}

        for row in applied_rows:
            applied_migrations[row[0]] = row[1].strip()

        local_versions = set()

        for path in migration_files:
            local_versions.add(path.stem)

        unknown_versions = []

        for version in applied_migrations:

            if version not in local_versions:
                unknown_versions.append(version)

        if unknown_versions:

            raise RuntimeError(
                "Database contains migrations that are missing "
                "from the repository: "
                + ", ".join(sorted(unknown_versions))
            )

        print("-----------------------------------")
        print("Applying database migrations.")

        for path in migration_files:

            version = path.stem

            migration_checksum = calculate_file_checksum(
                path
            )

            existing_checksum = applied_migrations.get(
                version
            )

            if existing_checksum is not None:

                if existing_checksum != migration_checksum:

                    raise RuntimeError(
                        f"Migration checksum mismatch: {version}. "
                        "An applied migration must never be modified. "
                        "Create a new migration instead."
                    )

                print(
                    f"Migration '{version}' already applied. Skipping."
                )

                continue

            migration_sql = path.read_text(
                encoding="utf-8"
            )

            print(
                f"Applying migration '{version}'."
            )

            # SQL and its journal entry are committed together.
            conn.execute(
                migration_sql,
                prepare=False
            )

            conn.execute(
                """
                INSERT INTO schema_migrations (
                    version,
                    checksum
                )
                VALUES (%s, %s)
                """,
                (
                    version,
                    migration_checksum
                )
            )

            print(
                f"Migration '{version}' applied successfully."
            )

    print("All database migrations are up to date.")


# ============================================================
# Default supplier
# ============================================================

def ensure_default_supplier(database_url):

    with psycopg.connect(database_url) as conn:

        conn.execute("""
            INSERT INTO suppliers (
                id,
                name
            )
            VALUES (
                30,
                'BookFlow Demo Supplier'
            )
            ON CONFLICT (id) DO NOTHING
        """)

        conn.execute("""
            SELECT setval(
                pg_get_serial_sequence('suppliers', 'id'),
                GREATEST(COALESCE(MAX(id), 1), 1),
                COUNT(*) > 0
            )
            FROM suppliers
        """)

    print("Default supplier checked.")


# ============================================================
# Initialization
# ============================================================

def main():

    admin_url = os.environ["ADMIN_DATABASE_URL"]

    database = os.getenv(
        "APP_DATABASE",
        "bookflow"
    )

    app_user = os.getenv(
        "APP_USER",
        "bookflow"
    )

    app_password = os.getenv(
        "APP_PASSWORD",
        "bookflow_dev_password"
    )

    replication_user = os.getenv(
        "REPLICATION_USER",
        "replicator"
    )

    replication_password = os.getenv(
        "REPLICATION_PASSWORD",
        "replicator_dev_password"
    )

    print("========== DATABASE INITIALIZATION ==========")

    # --------------------------------------------------------
    # 1. Ensure PostgreSQL roles and database
    # --------------------------------------------------------

    with psycopg.connect(
        admin_url,
        autocommit=True
    ) as conn:

        ensure_role(
            conn,
            app_user,
            app_password
        )

        ensure_role(
            conn,
            replication_user,
            replication_password,
            replication=True
        )

        ensure_database(
            conn,
            database,
            app_user
        )

    database_url = make_conninfo(
        host="postgres-primary",
        port=5432,
        dbname=database,
        user=app_user,
        password=app_password
    )

    # --------------------------------------------------------
    # 2. Apply base schema
    # --------------------------------------------------------

    apply_schema(database_url)

    # --------------------------------------------------------
    # 3. Ensure generated CSV files
    # --------------------------------------------------------

    ensure_csv_data()

    # --------------------------------------------------------
    # 4. Seed initial data if database is empty
    # --------------------------------------------------------

    seed_database(database_url)

    # --------------------------------------------------------
    # 5. Apply versioned migrations
    # --------------------------------------------------------

    apply_migrations(database_url)
    seed_demand_events(database_url)
    # --------------------------------------------------------
    # 6. Ensure default supplier
    # --------------------------------------------------------

    ensure_default_supplier(database_url)

    print("-----------------------------------")
    print("Database initialization completed.")
    print("Existing data preserved.")
    print("==============================================")


if __name__ == "__main__":
    main()
