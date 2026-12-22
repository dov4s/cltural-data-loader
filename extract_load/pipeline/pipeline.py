"""Main module to run pipeline"""
import os
from dotenv import load_dotenv

import readers
import loaders

def run_pipeline(
        reader: readers.Reader,
        loader: loaders.JSONBLoader,
        conninfo: str,
        ) -> None:
    batches = reader.read_batches()
    loader.load(batches, conninfo)

def main() -> None:
    load_dotenv()

    user = "loader"
    password = os.getenv("LOADER_PASSWORD")
    host = os.getenv("POSTGRES_HOST")
    port = os.getenv("POSTGRES_PORT")
    db = os.getenv("POSTGRES_DB")

    conninfo = f"postgresql://{user}:{password}@{host}:{port}/{db}"

    reader = readers.JSONReader(
        batch_size=1000,
        file_path=r'data/test.json',
        prefix='files.item',
    )

    loader = loaders.JSONBLoader(
        schema='raw',
        table='test_1',
    )

    run_pipeline(reader, loader, conninfo)

if __name__ == '__main__':
    main()
