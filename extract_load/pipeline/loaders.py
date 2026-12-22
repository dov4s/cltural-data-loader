"""Module providing loaders for pipeline"""
import csv
from abc import ABC, abstractmethod
from datetime import datetime

import psycopg
from psycopg import sql
from psycopg.types.json import Jsonb

import yaml
from readers import JSONReader

class LoaderException(Exception):
    """Loader exception class. Takes attributes from failed loader"""
    def __init__(self, message: str, **kwargs) -> None:
        self.message = message
        self.attributes = kwargs  # any passed variables

    def __str__(self) -> str:
        """Return exception message and any other variables"""
        return self.message + '\n' + '\n'.join(
            f'{key}={value}'
            for key, value in self.attributes.items()
            )

class Loader(ABC):
    """Base class for loaders"""
    def __init__(self, schema: str, table: str) -> None:
        self.schema = schema  # always raw
        self.table = table  # source name from config

    @abstractmethod
    def _generate_sql(self)  -> tuple[sql.Composed, sql.Composed]:
        """Generate create table and copy data sql queries"""

    @abstractmethod
    def load(self, conninfo: str) -> None:
        """Load data into postgres"""

class DataTracker:
    """Track what's loaded"""
    def __init__(
            self,
            tracker_config_path: str,
            ) -> None:
        self.tracker_config_path = tracker_config_path

    def load_data_tracker_config(self) -> dict[str, str]:
        """Load data tracker file"""
        try:
            with open(self.tracker_config_path, 'r', encoding='utf-8') as f:
                tracker_config = yaml.load(f, yaml.CLoader)
                if not tracker_config:
                    return {}
                return tracker_config

        except FileNotFoundError as e:
            raise LoaderException(
                'Data tracker not found',
                tracker_config_path=self.tracker_config_path,
                ) from e

    def __contains__(self, table: str) -> bool:
        """Check if the table is already loaded"""
        is_loaded = table in self.load_data_tracker_config()

        return is_loaded

    def add_data_to_tracker_config(self, table: str):
        """Add table name and date to tracker config if loaded"""
        data = self.load_data_tracker_config()
        data[table] = str(datetime.now())

        with open(self.tracker_config_path, 'w', encoding='utf-8') as f:
            yaml.dump(data, f)

class CSVFileLoader(Loader):
    """Load CSV directly from file"""
    def __init__(
            self,
            schema: str,
            table: str,
            file_path: str,
            delimiter: str = ',',
            ) -> None:
        super().__init__(schema, table)
        self.delimiter = delimiter
        self.file_path = file_path

    def _generate_sql(self) -> tuple[sql.Composed, sql.Composed]:
        try:
            with open(self.file_path, 'r', encoding='utf-8', newline='') as f:
                cols = next(csv.reader(f, delimiter=self.delimiter))
        except (OSError, UnicodeDecodeError, csv.Error) as e:
            raise LoaderException(
                'Failed to read csv',
                file_path=self.file_path,
                ) from e

        create_table_cols = sql.SQL(', ').join([  # col + type (text)
            sql.SQL('{col} text').format(col=sql.Identifier(col))
            for col in cols
        ])
        copy_cols = sql.SQL(', ').join([sql.Identifier(col) for col in cols])

        table_query = sql.SQL("""
            create table if not exists {table} ({create_table_cols})
            """).format(
                table=sql.Identifier(self.schema, self.table),
                create_table_cols=create_table_cols,
                )
        copy_query = sql.SQL("""
            copy {table} ({copy_cols}) from stdin
            with (format csv, header true, delimiter {delimiter})
            """).format(
                table=sql.Identifier(self.schema, self.table),
                copy_cols=copy_cols,
                delimiter=self.delimiter,
                )

        return table_query, copy_query

    def load(self, conninfo: str) -> None:
        table_query, copy_query = self._generate_sql()
        try:
            with psycopg.connect(conninfo=conninfo) as conn:
                with conn.transaction():
                    with conn.cursor() as cur:
                        cur.execute(table_query)
                        with cur.copy(copy_query) as copy:
                            with open(self.file_path, 'r') as f:
                                for line in f:
                                    copy.write(line)
        except psycopg.errors.Error as e:
            raise LoaderException(
                'Failed to load CSV',
                file_path=self.file_path
                ) from e
        except OSError as e:
            raise LoaderException(
                'Failed to read CSV',
                file_path=self.file_path
            ) from e

class JSONLoader(Loader):
    """Load data from a JSONReader"""
    def __init__(
            self,
            schema: str,
            table: str,
            json_reader: JSONReader
            ) -> None:
        super().__init__(schema, table)
        self.json_reader = json_reader

    def _generate_sql(self) -> tuple[sql.Composed, sql.Composed]:
        table_query = sql.SQL("""
            create table if not exists {table} (
                data jsonb
            )
            """).format(table=sql.Identifier(self.schema, self.table))

        copy_query = sql.SQL("""
            copy {table} (data) from stdin
            """).format(table=sql.Identifier(self.schema, self.table))

        return table_query, copy_query

    def load(self, conninfo: str) -> None:
        """load batches from reader into the database"""
        table_query, copy_query = self._generate_sql()

        try:
            with psycopg.connect(conninfo=conninfo) as conn:
                with conn.transaction():
                    with conn.cursor() as cur:
                        cur.execute(table_query)
                        with cur.copy(copy_query) as copy:
                            for batch in self.json_reader.read_batches():
                                for item in batch:
                                    copy.write_row([Jsonb(item)])
        except psycopg.errors.Error as e:
            raise LoaderException('Failed to load JSONB') from e
