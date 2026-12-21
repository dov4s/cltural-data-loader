#!/usr/bin/env bash
source .env

docker compose -p postgis exec -T db psql -U postgres -d "$POSTGRES_DB" \
    -v ADMIN_PASSWORD="$ADMIN_PASSWORD" \
    -v LOADER_PASSWORD="$LOADER_PASSWORD" \
    -v TRANSFORMER_PASSWORD="$TRANSFORMER_PASSWORD" \
    -v READER_PASSWORD="$READER_PASSWORD" \
    -v POSTGRES_DB="$POSTGRES_DB" \
< init.sql
