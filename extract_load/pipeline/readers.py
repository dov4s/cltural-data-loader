from abc import ABC, abstractmethod
from collections.abc import Iterator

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
        Stream the source item by item
        col:value (str:str) for CSV and key:value (str:any) for JSON
        """
