"""Main module to run pipeline"""
import os
import yaml
from dotenv import load_dotenv

import readers
import loaders

class PipelineException(Exception):
    """Pipeline exception class"""
    def __init__(self, message: str) -> None:
        self.message = message

    def __str__(self) -> str:
        """Return exception message"""
        return self.message

def read_config(path: str) -> dict:
    """Read config file"""
    with open(path, "r", encoding='utf-8') as f:
        config = yaml.load(f, yaml.CLoader)

    return config

def generate_conninfo() -> str:
    """Read .env and generate conninfo for loader"""
    load_dotenv()

    user = "loader"
    password = os.getenv("LOADER_PASSWORD")
    host = os.getenv("POSTGRES_HOST")
    port = os.getenv("POSTGRES_PORT")
    db = os.getenv("POSTGRES_DB")

    conninfo = f"postgresql://{user}:{password}@{host}:{port}/{db}"

    return conninfo

def generate_json_reader(source_config: dict) -> readers.JSONReader:
    """Generate reader based on config"""
    reader = source_config['reader']

    if reader == 'overpass_api':
        return readers.OverpassAPIReader(
            batch_size=source_config['batch_size'],
            url=source_config['url'],
            data=source_config['data'],
            headers=source_config['headers'],
            prefix=source_config['prefix'],
        )

    if reader == 'json_file':
        return readers.JSONFileReader(
            batch_size=source_config['batch_size'],
            file_path=source_config['file_path'],
            prefix=source_config['prefix'],
        )

    raise PipelineException(f'There is no such reader: {reader}')

def generate_loader(
        source_config: dict,
        table_name: str,
        schema: str = 'raw',
        ) -> loaders.Loader:
    """Generate loader based on config"""
    loader = source_config['loader']

    if loader == 'json_loader':
        reader = generate_json_reader(source_config)
        return loaders.JSONLoader(
            json_reader=reader,
            schema=schema,
            table=table_name,
        )

    if loader == 'csv_loader':
        return loaders.CSVFileLoader(
            file_path=source_config['file_path'],
            schema=schema,
            table=table_name,
            delimiter=source_config['delimiter'],
        )

    raise PipelineException(f'There is no such loader: {loader}')

def main() -> None:
    """Generate loader and reader based on config and run pipeline"""
    config = read_config('to_load.yml')
    conninfo = generate_conninfo()

    source_input = input(
        'Введите источники из конфига через пробел или Enter (запуск по всем): '
        ).strip()

    if source_input:
        sources = source_input.split()
    else:
        sources = config.keys()

    for source in sources:
        if source not in config:
            raise PipelineException(f'There is no such source: {source}')
        if source in tracker:  # overloading
            raise PipelineException(f'The source was already loaded: {source}')
        
        loader = generate_loader(
            source_config=config[source],
            table_name=source,
            schema='raw'
            )

        loader.load(conninfo)

if __name__ == '__main__':
    main()
