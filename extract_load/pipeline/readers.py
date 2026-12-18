from abc import ABC, abstractmethod
from collections.abc import Iterator

class Reader(ABC):
    """Base class for reading files or fetching API"""
    @abstractmethod
    def get_columns(self) -> list[str] | None:
        """Return list of column names for a PostgreSQL table"""

    def read(self, batch_size, **kwargs) -> Iterator[list[list[str]]] | None:
        """Read the source in batches"""
        batch = self._get_batch(batch_size, **kwargs)
        while batch:
            yield batch
            batch = self._get_batch(batch_size, **kwargs)

    @abstractmethod
    def _get_batch(self, batch_size, **kwargs) -> list[list[str]] | None:
        """Method to get a batch of data."""
