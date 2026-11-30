# ISPyB database for local development, built from the published schema release.
# Mirrors the database set-up in .github/workflows/ci.yml.

FROM docker.io/library/alpine:3.20 AS schema

ARG ISPYB_DATABASE_SCHEMA=5.2.0
ARG ISPYB_DATABASE_SHA256=eacc5232ed2e76095578103551ae09543faf28bba8da3c0f062934f0e2db7a95

RUN \
    apk add --no-cache curl && \
    curl -fsSL -o /tmp/ispyb-database.tar.gz \
        "https://github.com/DiamondLightSource/ispyb-database/releases/download/v${ISPYB_DATABASE_SCHEMA}/ispyb-database-${ISPYB_DATABASE_SCHEMA}.tar.gz" && \
    echo "${ISPYB_DATABASE_SHA256}  /tmp/ispyb-database.tar.gz" | sha256sum -c - && \
    mkdir /schema /initdb && \
    tar -xzf /tmp/ispyb-database.tar.gz -C /schema && \
    cp /schema/schemas/ispyb/tables.sql /initdb/01-tables.sql && \
    cp /schema/schemas/ispyb/lookups.sql /initdb/02-lookups.sql && \
    cp /schema/schemas/ispyb/data.sql /initdb/03-data.sql && \
    cp /schema/schemas/ispyb/routines.sql /initdb/04-routines.sql && \
    cp /schema/grants/ispyb_processing.sql /initdb/05-grants-processing.sql && \
    cp /schema/grants/ispyb_import.sql /initdb/06-grants-import.sql && \
    # Same patch as CI: newer dumps start with an escape the CLI client rejects
    sed -i 's/\\-/-/g' /initdb/*.sql


FROM docker.io/library/mariadb:11.4

COPY --from=schema /initdb/ /docker-entrypoint-initdb.d/
COPY --chmod=0644 07-users.sh /docker-entrypoint-initdb.d/07-users.sh

# Schema change proposed to the ISPyB collaboration but not yet in a release:
# BLSample.support widened from 50 to 255 characters to hold the full grid description
COPY --chmod=0644 proposed/2026_11_30_BLSample_support_length.sql /docker-entrypoint-initdb.d/08-proposed-BLSample_support_length.sql
