# Murfey development stack with ISPyB

A Docker Compose stack that runs Murfey next to the services it talks to:

| Service             | What it is                                                                                                                                         |
| ------------------- | -------------------------------------------------------------------------------------------------------------------------------------------------- |
| `ispyb`             | MariaDB with the published [ISPyB schema](https://github.com/DiamondLightSource/ispyb-database) (v5.2.0, checksum-verified), seeded with one visit |
| `murfey-db`         | PostgreSQL for Murfey's own tables                                                                                                                 |
| `rabbitmq`          | Message broker the Murfey server connects to at start-up                                                                                           |
| `murfey-init`       | One-off job: writes configuration with fresh secrets, creates Murfey's tables and a login                                                          |
| `murfey-server`     | `murfey.server`                                                                                                                                    |
| `instrument-server` | `murfey.instrument_server`, standing in for the microscope side                                                                                    |

The database set-up follows `.github/workflows/ci.yml`, with the same database users, so the
same stack can also run Murfey's test suite.

## Run it

```bash
cd dev-stack
docker compose build
docker compose up -d
docker compose ps          # wait until murfey-server and instrument-server are healthy
```

The Murfey server is then at <http://127.0.0.1:8000> (interactive API docs at `/docs`), the
ISPyB database at `127.0.0.1:13306`, and the RabbitMQ console at <http://127.0.0.1:15672>.
Ports can be changed with `MURFEY_SERVER_PORT`, `ISPYB_PORT` and `RABBITMQ_MANAGEMENT_PORT`.

To build against a different Murfey checkout, set `MURFEY_SOURCE` to its path (default: the
repository this folder is in). If your user ID is not 1000, set `LOCAL_UID` and `LOCAL_GID`
so files written into this folder belong to you.

Stop with `docker compose down`; add `-v` to delete the databases and generated
configuration as well.

## Cassette layout demonstration

The seeded visit, `cm40001-1` on instrument `m12`, has grids registered the way sample shipping
(SCAUP) registers them in ISPyB: a puck holding two grid boxes, plus a grid box shipped on its
own. Six grids have an autoloader cassette slot (`BLSample.subLocation`), one does not, and two
claim the same slot. Each grid's material, foil, mesh and hole size are in `BLSample.support`,
for example `Quantifoil gold, Holey carbon, 300 mesh, R 1.2/1.3`.

```bash
docker compose run --rm demo
```

The demo logs in, creates a Murfey session for the visit, links the instrument server to it and
asks the Murfey server to export the cassette layout. The server reads the slots from ISPyB and
sends them to the instrument server, which writes:

```
out/cassette-layouts/cm40001-1/cassette_layout.json
out/cassette-layouts/cm40001-1/cassette_layout.csv
```

The folder is set per instrument by `cassette_layout_directory` in `config/machine_config.yaml`.

## Test suite

```bash
docker compose build
docker compose --profile test run --rm tests                    # whole suite
docker compose --profile test run --rm tests python -m pytest tests/server/test_ispyb.py
```

The tests run against the source tree at `MURFEY_SOURCE`, which is mounted rather than copied,
with fresh databases held in memory. After adding or changing API routes, regenerate the route
manifest the same way:

```bash
docker compose --profile test run --rm --no-deps tests \
    python -c "from murfey.cli.generate_route_manifest import run; run()"
```

Remove the test databases afterwards with `docker compose --profile test down`.

## Limits

- Everything here is for development: the passwords are defaults, and every published port is
  bound to `127.0.0.1` only.
- The server runs one worker, because tokens for linked instrument servers are kept in process
  memory.
- SCAUP itself is not in the stack. It needs an authentication service and Expeye (ISPyB's REST
  API), so its output is seeded straight into the database instead.
- The ISPyB image applies one schema change that is not yet in a release:
  `ispyb/proposed/2026_11_30_BLSample_support_length.sql` widens `BLSample.support` from 50 to
  255 characters, which a full grid description can need. The test databases get it too.
- No data transfer or processing services run; `data_transfer_enabled` and
  `processing_enabled` are off for the instrument.
