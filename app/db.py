"""MariaDB storage. Each request owns its connection; values use SQL parameters."""

import pymysql


class StorageError(Exception):
    pass


class MariaDBStore:
    def __init__(self, config):
        self.options = dict(
            unix_socket=config.get("DB_SOCKET", "/run/mysqld/mysqld.sock"),
            user="jlweek5",
            password=config["DB_PASSWORD"],
            database="jlweek5",
            charset="utf8mb4",
            autocommit=False,
            cursorclass=pymysql.cursors.DictCursor,
            connect_timeout=5,
            read_timeout=10,
            write_timeout=10,
        )

    def ping(self):
        try:
            with pymysql.connect(**self.options) as connection:
                with connection.cursor() as cursor:
                    cursor.execute("SELECT 1")
                    cursor.fetchone()
        except pymysql.MySQLError as exc:
            raise StorageError("Database unavailable") from exc

    def messages(self, conversation_id):
        try:
            with pymysql.connect(**self.options) as connection:
                with connection.cursor() as cursor:
                    cursor.execute(
                        "SELECT role, content FROM messages "
                        "WHERE conversation_id = %s ORDER BY id ASC LIMIT 100",
                        (conversation_id,),
                    )
                    return list(cursor.fetchall())
        except pymysql.MySQLError as exc:
            raise StorageError("Cannot read messages") from exc

    def save_turn(self, conversation_id, question, answer):
        try:
            with pymysql.connect(**self.options) as connection:
                try:
                    with connection.cursor() as cursor:
                        cursor.executemany(
                            "INSERT INTO messages (conversation_id, role, content) "
                            "VALUES (%s, %s, %s)",
                            [
                                (conversation_id, "user", question),
                                (conversation_id, "assistant", answer),
                            ],
                        )
                    connection.commit()
                except pymysql.MySQLError:
                    connection.rollback()
                    raise
        except pymysql.MySQLError as exc:
            raise StorageError("Cannot save conversation") from exc
