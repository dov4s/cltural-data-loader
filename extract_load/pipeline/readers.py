"""Module providing readers for pipeline"""
import csv
from abc import ABC, abstractmethod
from collections.abc import Iterator

import requests
import ijson

class ReaderException(Exception):
    """Reader exception class. Takes attributes from failed reader"""
    def __init__(self, **kwargs) -> None:
        self.attributes = kwargs  # failed class attributes

    def __str__(self) -> str:
        """Return kwargs (class name and attributes)"""
        return '\n'.join(
            f'{key}={value}'
            for key, value in self.attributes.items()
            )

class Reader(ABC):
    """Base class for reading files or fetching API"""
    def __init__(self, batch_size: int) -> None:
        self.batch_size = batch_size
        if self.batch_size <= 0:
            raise ValueError("batch_size must be > 0")

    def read_batches(self) -> Iterator[list[dict]]:
        """Pack streamed items into batches"""

        batch = []
        for item in self._read_items():
            batch.append(item)
            if len(batch) == self.batch_size:
                yield batch
                batch = []
        if batch:
            yield batch

    @abstractmethod
    def _read_items(self) -> Iterator[dict]:
        """
        Stream the source row by row (CSV) or item by item (JSON)
        col:value (str:str) for CSV and key:value (str:any) for JSON
        """

class CSVReader(Reader):
    """Get data from CSV"""
    def __init__(
            self,
            batch_size: int,
            file_path: str,
            delimiter: str = ','
            ) -> None:
        super().__init__(batch_size)
        self.file_path = file_path
        self.delimiter = delimiter

    def _read_items(self) -> Iterator[list[str]]:
        try:
            with open(self.file_path, 'r', encoding='utf-8', newline='') as f:
                for row in csv.reader(f, delimiter=self.delimiter):
                    yield row
        except (OSError, UnicodeDecodeError, csv.Error) as e:
            raise ReaderException(
                class_name=self.__class__.__name__,
                file_path=self.file_path,
                batch_size=self.batch_size,
                delimiter=self.delimiter,
            ) from e

class JSONReader(Reader):
    """Get data from JSON"""
    def __init__(self, batch_size: int, file_path: str, prefix: str) -> None:
        super().__init__(batch_size)
        self.file_path = file_path
        self.prefix = prefix

    def _read_items(self) -> Iterator[dict]:
        try:
            with open(self.file_path, 'rb') as f:
                for item in ijson.items(f, self.prefix, use_float=True):
                    yield item
        except (OSError, UnicodeDecodeError, ijson.JSONError) as e:
            raise ReaderException(
                class_name=self.__class__.__name__,
                file_path=self.file_path,
                batch_size=self.batch_size,
                prefix=self.prefix,
            ) from e

class OverpassAPIReader(Reader):
    """Get data from Overpass API"""
    def __init__(
            self,
            batch_size: int,
            url: str,
            data: str,
            headers: dict | None = None,  # basically user-agent only
            timeout: tuple = (20, 200),
            prefix: str = 'elements.item',
            ) -> None:
        super().__init__(batch_size)
        self.data = data
        self.url = url
        self.headers = headers
        self.timeout = timeout
        self.prefix = prefix

    def _read_items(self) -> Iterator[dict]:
        try:
            with requests.post(
                url=self.url,
                data={"data": self.data},  # appropriate way to send data
                headers=self.headers,      # according to Overpass docs
                timeout=self.timeout,
                stream=True
            ) as response:
                # solution description is here:
                # https://pypi.org/project/ijson/#user-content-faq
                response.raise_for_status()
                f = ijson.from_iter(response.iter_content(chunk_size=64*1024))
                for item in ijson.items(f, self.prefix, use_float=True):
                    yield item

        except (
            requests.exceptions.RequestException,
            UnicodeDecodeError,
            ijson.JSONError
            ) as e:
            raise ReaderException(
                class_name=self.__class__.__name__,
                url=self.url,
                data=self.data,
                user_agent=self.headers,
                batch_size=self.batch_size,
                prefix=self.prefix,
            ) from e
