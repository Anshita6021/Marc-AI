from contextlib import contextmanager

import mysql.connector
from flask import current_app


def get_connection():
    return mysql.connector.connect(**current_app.config["MYSQL_CONFIG"])


def query(statement, params=(), one=False):
    connection = get_connection()
    try:
        cursor = connection.cursor(dictionary=True)
        cursor.execute(statement, params)
        rows = cursor.fetchone() if one else cursor.fetchall()
        cursor.close()
        return rows
    finally:
        connection.close()


def execute(statement, params=()):
    connection = get_connection()
    try:
        cursor = connection.cursor()
        cursor.execute(statement, params)
        connection.commit()
        result = cursor.lastrowid
        cursor.close()
        return result
    except Exception:
        connection.rollback()
        raise
    finally:
        connection.close()


@contextmanager
def transaction():
    connection = get_connection()
    try:
        yield connection
        connection.commit()
    except Exception:
        connection.rollback()
        raise
    finally:
        connection.close()
