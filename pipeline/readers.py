"""Module providing JSON readers for pipeline"""
from abc import ABC, abstractmethod
from collections.abc import Iterator

lazy import requests
lazy import ijson

class ReaderException(Exception):
    """Reader exception class. Takes attributes from failed reader"""
    def __init__(self, message: str, **kwargs) -> None:
        self.message = message
        self.attributes = kwargs

    def __str__(self) -> str:
        """Return exception message and any other variables"""
        return self.message + '\n' + '\n'.join(
            f'{key}={value}'
            for key, value in self.attributes.items()
            )

class JSONReader(ABC):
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
        Stream the source item by item
        """

class JSONFileReader(JSONReader):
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
                'Failed to read file',
                file_path=self.file_path,
                prefix=self.prefix,
            ) from e

class OverpassAPIReader(JSONReader):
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
        response_text = None
        status_code = None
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
                status_code = response.status_code
                if not response.ok:
                    response_text = response.text[:2000]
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
                'Failed to get or read response',
                url=self.url,
                data=self.data,
                user_agent=self.headers,
                prefix=self.prefix,
                status_code=status_code,
                response=response_text,
            ) from e
