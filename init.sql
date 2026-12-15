create extension if not exists postgis;

create user admin with password :'admin_password';
create user loader with password :'loader_password';
create user transformer with password :'transformer_password';
create user reader with password :'reader_password';

alter database :"db_name" owner to admin;
create schema raw authorization admin;
create schema clean authorization admin;
create schema mart authorization admin;

grant pg_read_all_data to reader, admin, transformer;

grant create, usage on schema raw to loader;
grant create, usage on schema clean, mart to transformer;

grant loader, transformer to admin;
