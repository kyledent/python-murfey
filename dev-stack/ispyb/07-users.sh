# Sourced by the MariaDB entrypoint after the schema is loaded.
# Creates the same database users as .github/workflows/ci.yml, so the test suite and
# the demonstration stack connect with the same credentials.

docker_process_sql --database=mysql <<EOSQL
CREATE USER 'ispyb_api'@'%' IDENTIFIED BY 'password_1234';
GRANT ispyb_processing TO 'ispyb_api'@'%';
GRANT ispyb_import TO 'ispyb_api'@'%';
SET DEFAULT ROLE ispyb_processing FOR 'ispyb_api'@'%';
CREATE USER 'ispyb_api_future'@'%' IDENTIFIED BY 'password_4321';
GRANT SELECT ON \`${MARIADB_DATABASE}\`.* TO 'ispyb_api_future'@'%';
CREATE USER 'ispyb_api_sqlalchemy'@'%' IDENTIFIED BY 'password_5678';
GRANT SELECT, INSERT, UPDATE ON \`${MARIADB_DATABASE}\`.* TO 'ispyb_api_sqlalchemy'@'%';
EOSQL
