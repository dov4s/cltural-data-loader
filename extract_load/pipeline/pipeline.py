"""Main module to run pipeline"""
import os
from dotenv import load_dotenv

import readers
import loaders

def read_config(path: str) -> dict:
    """Read config file"""
    with open(path, "r", encoding='utf-8') as f:
        config = yaml.load(f, yaml.CLoader)

    return config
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
            raise ValueError(f'There is no such source: {source}')

        loader = generate_loader(
            source_config=config[source],
            table_name=source,
            schema='raw'
            )

        loader.load(conninfo)

if __name__ == '__main__':
    main()
