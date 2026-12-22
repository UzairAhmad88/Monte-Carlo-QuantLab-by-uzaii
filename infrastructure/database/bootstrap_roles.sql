-- Operational PostgreSQL role-separation bootstrap template (OD-2.6-01).
-- DO NOT hardcode passwords in this file. Supply via psql variables:
--   psql -v owner_role=quantlab_owner \
--        -v migrator_role=quantlab_migrator \
--        -v migrator_password="$MIGRATOR_PASSWORD" \
--        -v app_role=quantlab_app \
--        -v app_password="$APP_PASSWORD" \
--        -f infrastructure/database/bootstrap_roles.sql

CREATE ROLE :owner_role NOLOGIN NOSUPERUSER NOCREATEDB NOCREATEROLE NOINHERIT;
CREATE ROLE :migrator_role LOGIN NOSUPERUSER NOCREATEDB NOCREATEROLE NOINHERIT PASSWORD :'migrator_password';
CREATE ROLE :app_role LOGIN NOSUPERUSER NOCREATEDB NOCREATEROLE NOINHERIT PASSWORD :'app_password';

GRANT :owner_role TO :migrator_role;

SELECT current_database() AS db_name \gset
GRANT CREATE ON DATABASE :"db_name" TO :owner_role;
REVOKE CREATE ON DATABASE :"db_name" FROM :app_role;

CREATE SCHEMA IF NOT EXISTS quantlab AUTHORIZATION :owner_role;
REVOKE ALL ON SCHEMA quantlab FROM PUBLIC;
REVOKE ALL ON SCHEMA public FROM :app_role;
