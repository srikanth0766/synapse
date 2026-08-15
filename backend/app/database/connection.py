from contextlib import contextmanager

import mysql.connector

from app.core.config import get_env


def get_db_connection():
    return mysql.connector.connect(
        host=get_env("MYSQL_HOST", "127.0.0.1"),
        port=int(get_env("MYSQL_PORT", "3306")),
        user=get_env("MYSQL_USER", "root"),
        password=get_env("MYSQL_PASSWORD", ""),
        database=get_env("MYSQL_DATABASE", "dummy_synapse"),
    )


@contextmanager
def db_cursor(dictionary: bool = False):
    connection = get_db_connection()
    cursor = connection.cursor(dictionary=dictionary)
    try:
        yield connection, cursor
        connection.commit()
    except Exception:
        connection.rollback()
        raise
    finally:
        cursor.close()
        connection.close()
