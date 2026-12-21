from collections.abc import Iterator
from abc import ABC, abstractmethod

import psycopg
from psycopg import sql
from psycopg.types.json import Jsonb

class LoaderException(Exception):
    """Loader exception class. Takes attributes from failed loader"""
    def __init__(self, **kwargs) -> None:
        self.attributes = kwargs  # failed class attributes

    def __str__(self) -> str:
        """Return kwargs (class name and attributes)"""
        return '\n'.join(
            f'{key}={value}'
            for key, value in self.attributes.items()
            )

class Loader(ABC):
    def __init__(self, schema: str, table: str) -> None:
        self.schema = schema
        self.table = table

    @abstractmethod
    def load(self, conninfo: str):
        """Load data to database"""

class JSONBLoader:
    """"""
    def __init__(
            self,
            schema: str,
            table: str,
            ) -> None:
        self.schema = schema
        self.table = table

    def load(
        self,
        batches: Iterator[list[dict]],
        conninfo: str,
        ):
        """loads all batches into the database"""
        table_query = sql.SQL("""
            create table if not exists {table} (
                data jsonb
            )
            """).format(table=sql.Identifier(self.schema, self.table))

        load_query = sql.SQL("""
            copy {table} (data) from stdin
            """).format(table=sql.Identifier(self.schema, self.table))

        try:
            with psycopg.connect(conninfo=conninfo) as conn:
                with conn.transaction():
                    with conn.cursor() as cur:
                        cur.execute(table_query)
                        with cur.copy(load_query) as copy:
                            for batch in batches:
                                for item in batch:
                                    copy.write_row([Jsonb(item)])
        except psycopg.errors.Error as e:
            raise LoaderException(
                class_name=self.__class__.__name__,
                schema=self.schema,
                table=self.table,
                ) from e
