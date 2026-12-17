create extension if not exists postgis;

create user admin with password :'ADMIN_PASSWORD';
create user loader with password :'LOADER_PASSWORD';
create user transformer with password :'TRANSFORMER_PASSWORD';
create user reader with password :'READER_PASSWORD';

alter database :"POSTGRES_DB" owner to admin;
create schema raw authorization admin;
create schema clean authorization admin;
create schema mart authorization admin;

grant pg_read_all_data to reader, admin, transformer;

grant create, usage on schema raw to loader;
grant create, usage on schema clean, mart to transformer;

grant loader, transformer to admin;
