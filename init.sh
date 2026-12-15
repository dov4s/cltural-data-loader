#!/usr/bin/env bash
source .env

docker compose -p postgis exec -T db psql -U postgres -d "$db_name" \
    -v admin_password="$admin_password" \
    -v loader_password="$loader_password" \
    -v transformer_password="$transformer_password" \
    -v reader_password="$reader_password" \
    -v db_name="$db_name" \
< init.sql
