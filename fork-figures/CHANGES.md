# Changes in this fork

All on branch [`cassette-layout-export`](https://github.com/kyledent/python-murfey/tree/cassette-layout-export),
on top of upstream `main`.

## Commits

| Commit                                                         | What it does                                                                                                                                   |
| -------------------------------------------------------------- | ---------------------------------------------------------------------------------------------------------------------------------------------- |
| Annotate instrument server tokens and server URL default       | Fixes two existing mypy errors that make pre-commit fail on any change to `instrument_server/api.py`. Independent of the rest; can be dropped. |
| Export the autoloader cassette layout to the instrument server | The export endpoint, the ISPyB query and the instrument-server writer                                                                          |
| Include each grid's support in the cassette layout             | Carries `BLSample.support` into the files                                                                                                      |
| Keep a dated history of cassette layouts for a visit           | Writes a new dated pair only when the layout changes, and records what changed                                                                 |

## What changed, by file

| File                                  | Change                                                                                                                                      |
| ------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------- |
| `src/murfey/util/config.py`           | New machine configuration key `cassette_layout_directory`: where the instrument server writes layouts                                       |
| `src/murfey/util/models.py`           | `CassetteSlot`, `CassetteLayout`, `CassetteLayoutRequest`, and the history models `CassetteLayoutRecord`, `CassetteChanges`, `CassetteMove` |
| `src/murfey/server/ispyb.py`          | `get_cassette_slots()`: the grids of a visit with a cassette slot, with their grid box and puck                                             |
| `src/murfey/server/api/instrument.py` | `POST /instrument_server/visits/{visit_name}/sessions/{session_id}/cassette_layout`                                                         |
| `src/murfey/instrument_server/api.py` | `POST /visits/{visit_name}/sessions/{session_id}/cassette_layout`: compares with the current copy and writes the dated files                |
| `src/murfey/util/route_manifest.yaml` | Regenerated for the two new routes                                                                                                          |

![One export of the cassette layout](figures/export_flow.svg)

## Configuration

```yaml
m12:
  instrument_server_url: http://instrument-server:8001
  cassette_layout_directory: /path/on/the/instrument/server/side
```

Layouts for a visit go to `<cassette_layout_directory>/<visit>/`.

## Tests

The new tests cover:

- the ISPyB query against a real ISPyB test database, with decoys: a grid with no slot, and a
  grid on another visit;
- the server endpoint: forwarding, a missing layout folder, and a visit that does not belong to
  the session;
- the instrument-server writer: the first layout, an unchanged layout, each kind of change, and
  two layouts within the same second.

The whole suite (738 tests, plus upstream's 2 skipped) passes with the same database set-up as
`.github/workflows/ci.yml`, and all pre-commit hooks pass.

## Trying it

The [`ispyb-dev-stack`](https://github.com/kyledent/python-murfey/tree/ispyb-dev-stack) branch
has a Docker Compose stack with ISPyB, PostgreSQL, RabbitMQ, the Murfey server and an
instrument server, seeded with a visit whose grids are registered the way SCAUP registers
them:

```bash
cd dev-stack
docker compose build
docker compose up -d
docker compose run --rm demo                     # export the layout for the seeded visit
docker compose --profile test run --rm tests     # the test suite, as in CI
```

## Notes for review

- An export only happens when the endpoint is called; nothing triggers it automatically yet.
- The tokens linking the server to instrument servers are held in process memory, so a server
  running several workers can lose a link between them. The dev stack runs one worker.
- The order of deployment against SCAUP and ISPyB is in [SCHEME.md](SCHEME.md#order-of-deployment).
