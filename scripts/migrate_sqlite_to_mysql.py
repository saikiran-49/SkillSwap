
import sys
import sqlite3
from datetime import datetime
from pathlib import Path

from sqlalchemy import (
    Boolean,
    DateTime,
    MetaData,
    Table,
    func,
    inspect,
    select,
)

PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT))

from app import create_app
from app.extensions import db


SQLITE_PATH = PROJECT_ROOT / "instance" / "skillswap.db"

TABLE_ORDER = [
    "skills",
    "users",
    "exchange_listings",
    "exchange_requests",
    "notifications",
    "conversations",
    "messages",
    "exchange_sessions",
]


def convert_value(value, column):
    if value is None:
        return None

    if isinstance(column.type, DateTime):
        if isinstance(value, str):
            return datetime.fromisoformat(value)

    if isinstance(column.type, Boolean):
        return bool(value)

    return value


def main():
    if not SQLITE_PATH.exists():
        raise FileNotFoundError(
            f"SQLite database not found: {SQLITE_PATH}"
        )

    app = create_app()

    with app.app_context():

        print("Checking source and destination databases...")

        sqlite_conn = sqlite3.connect(str(SQLITE_PATH))
        sqlite_conn.row_factory = sqlite3.Row

        try:
            sqlite_conn.execute("PRAGMA query_only = ON")

            sqlite_tables = {
                row["name"]
                for row in sqlite_conn.execute(
                    """
                    SELECT name
                    FROM sqlite_master
                    WHERE type = 'table'
                    AND name NOT LIKE 'sqlite_%'
                    """
                ).fetchall()
            }

            mysql_inspector = inspect(db.engine)
            mysql_tables = set(
                mysql_inspector.get_table_names()
            )

            for table_name in TABLE_ORDER:
                if table_name not in sqlite_tables:
                    raise RuntimeError(
                        f"Missing SQLite table: {table_name}"
                    )

                if table_name not in mysql_tables:
                    raise RuntimeError(
                        f"Missing MySQL table: {table_name}"
                    )

            mysql_metadata = MetaData()
            mysql_metadata.reflect(
                bind=db.engine,
                only=TABLE_ORDER
            )

            source_counts = {}
            destination_counts = {}

            print("\nChecking record counts...")

            with db.engine.connect() as connection:
                for table_name in TABLE_ORDER:
                    source_count = sqlite_conn.execute(
                        f'SELECT COUNT(*) FROM "{table_name}"'
                    ).fetchone()[0]

                    mysql_table = mysql_metadata.tables[
                        table_name
                    ]

                    destination_count = connection.execute(
                        select(func.count()).select_from(
                            mysql_table
                        )
                    ).scalar_one()

                    source_counts[table_name] = source_count
                    destination_counts[table_name] = destination_count

                    print(
                        f"{table_name}: "
                        f"SQLite={source_count}, "
                        f"MySQL={destination_count}"
                    )

            if any(destination_counts.values()):
                raise RuntimeError(
                    "MySQL application tables are not empty. "
                    "Transfer cancelled to prevent duplicates."
                )

            print("\nChecking column compatibility...")

            for table_name in TABLE_ORDER:
                sqlite_columns = {
                    row["name"]
                    for row in sqlite_conn.execute(
                        f'PRAGMA table_info("{table_name}")'
                    ).fetchall()
                }

                mysql_columns = {
                    column.name
                    for column in mysql_metadata.tables[
                        table_name
                    ].columns
                }

                if sqlite_columns != mysql_columns:
                    raise RuntimeError(
                        f"Column mismatch in {table_name}"
                    )

            print("All columns match.")

            print("\nStarting data transfer...")

            with db.engine.begin() as connection:

                for table_name in TABLE_ORDER:
                    mysql_table = mysql_metadata.tables[
                        table_name
                    ]

                    sqlite_rows = sqlite_conn.execute(
                        f'SELECT * FROM "{table_name}"'
                    ).fetchall()

                    records = []

                    for row in sqlite_rows:
                        record = {}

                        for column in mysql_table.columns:
                            value = row[column.name]

                            record[column.name] = convert_value(
                                value,
                                column
                            )

                        records.append(record)

                    if records:
                        connection.execute(
                            mysql_table.insert(),
                            records
                        )

                    print(
                        f"Transferred {len(records)} "
                        f"records from {table_name}"
                    )

                print("\nVerifying transferred records...")

                for table_name in TABLE_ORDER:
                    mysql_table = mysql_metadata.tables[
                        table_name
                    ]

                    actual_count = connection.execute(
                        select(func.count()).select_from(
                            mysql_table
                        )
                    ).scalar_one()

                    expected_count = source_counts[table_name]

                    if actual_count != expected_count:
                        raise RuntimeError(
                            f"Count mismatch in {table_name}: "
                            f"expected {expected_count}, "
                            f"found {actual_count}"
                        )

                    print(
                        f"{table_name}: "
                        f"{actual_count} records verified"
                    )

            print("\nSUCCESS!")
            print(
                "All SQLite application records were "
                "transferred and verified in MySQL."
            )

        finally:
            sqlite_conn.close()


if __name__ == "__main__":
    main()
