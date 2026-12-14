"""MySQL connection settings and connection factory for GymFlow."""

from contextlib import contextmanager
import os

import pymysql


def get_connection() -> pymysql.connections.Connection:
    """Open a connection to the GymFlow database using environment variables."""
    user = os.getenv("GYMFLOW_DB_USER")
    if not user:
        raise RuntimeError("Set the GYMFLOW_DB_USER environment variable.")

    if "GYMFLOW_DB_PASSWORD" not in os.environ:
        raise RuntimeError("Set the GYMFLOW_DB_PASSWORD environment variable.")

    try:
        port = int(os.getenv("GYMFLOW_DB_PORT", "3306"))
    except ValueError as error:
        raise RuntimeError("GYMFLOW_DB_PORT must be a whole number.") from error

    return pymysql.connect(
        host=os.getenv("GYMFLOW_DB_HOST", "localhost"),
        port=port,
        user=user,
        password=os.environ["GYMFLOW_DB_PASSWORD"],
        database="gymflow",
        charset="utf8mb4",
        cursorclass=pymysql.cursors.DictCursor,
        connect_timeout=5,
    )


@contextmanager
def database_cursor(commit: bool = False):
    """Provide a cursor and always close its database connection."""
    connection = get_connection()
    try:
        with connection.cursor() as cursor:
            yield cursor
        if commit:
            connection.commit()
    finally:
        connection.close()
