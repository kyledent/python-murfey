# Cassette layout and grid support: the whole scheme

This scheme gets the grids registered for a visit, with their autoloader cassette slots and
grid descriptions, from sample shipping to a folder on the microscope side. The folder keeps a
dated record of every change. Three forks carry the changes:

| Fork                                                                  | Branch                                                                                               | Change                                                                   |
| --------------------------------------------------------------------- | ---------------------------------------------------------------------------------------------------- | ------------------------------------------------------------------------ |
| [kyledent/ispyb-database](https://github.com/kyledent/ispyb-database) | [`blsample-support-length`](https://github.com/kyledent/ispyb-database/tree/blsample-support-length) | Widen `BLSample.support` from 50 to 255 characters                       |
| [kyledent/scaup-backend](https://github.com/kyledent/scaup-backend)   | [`grid-support-to-ispyb`](https://github.com/kyledent/scaup-backend/tree/grid-support-to-ispyb)      | Send each grid's material, foil, mesh and hole size as `support`         |
| [kyledent/python-murfey](https://github.com/kyledent/python-murfey)   | [`cassette-layout-export`](https://github.com/kyledent/python-murfey/tree/cassette-layout-export)    | Export the cassette layout to the instrument server and keep its history |
|                                                                       | [`ispyb-dev-stack`](https://github.com/kyledent/python-murfey/tree/ispyb-dev-stack)                  | A Docker Compose stack with ISPyB that demonstrates it                   |

A fourth change, to Expeye (ISPyB's REST API), is needed but cannot be made here, because its
code is not public.

## The data path

![Grid details from sample shipping to the microscope](figures/scheme_overview.svg)

1. **Before the session,** users describe each grid in SCAUP's sample form. When a shipment is
   pushed, SCAUP sends each grid to ISPyB through Expeye: its name, its position in the grid
   box (`location`), its cassette slot (`subLocation`) and, with this change, its `support`.
   Every container SCAUP pushes is linked to the visit by `Container.sessionId`.
2. **During the session,** a call to the Murfey server's export endpoint reads the grids of the
   visit that have a cassette slot and sends them to the Murfey instrument server. The
   instrument server writes them to the folder named by `cassette_layout_directory` in the
   machine configuration.

## What ISPyB holds for each grid

| Information                     | ISPyB column                                  | Notes                                                                                       |
| ------------------------------- | --------------------------------------------- | ------------------------------------------------------------------------------------------- |
| Cassette slot                   | `BLSample.subLocation`                        |                                                                                             |
| Name                            | `BLSample.name`                               | at most 45 characters                                                                       |
| Position in its grid box        | `BLSample.location`                           |                                                                                             |
| Material, foil, mesh, hole size | `BLSample.support`                            | one line, e.g. `Quantifoil gold, Holey carbon, 300 mesh, R 1.2/1.3`; needs the wider column |
| Comments                        | `BLSample.comments`                           |                                                                                             |
| Grid box                        | `BLSample.containerId`                        | SCAUP pushes no name or code for a grid box                                                 |
| Puck                            | `Container.parentContainerId` of the grid box | `Container.code` holds the puck's registered barcode, if one was chosen                     |

SCAUP records more than ISPyB receives: the macromolecule, buffer, concentration, vitrification
method and conditions, and each grid box's name and position in its puck. None of these are
pushed to ISPyB today.

## One export

![One export of the cassette layout](figures/export_flow.svg)

The Murfey server refuses an export when the visit does not belong to the session, when no
layout folder is configured for the instrument, or when ISPyB cannot be reached. Otherwise it
sends every grid of the visit that has a slot, and lists in `shared_slots` any slot claimed by
more than one grid.

### The files

| File                                                | Written                                                                  |
| --------------------------------------------------- | ------------------------------------------------------------------------ |
| `cassette_layout_<YYYYmmdd_HHMMSS>.json` and `.csv` | once for each layout that differs from the one before; never overwritten |
| `cassette_layout.json` and `.csv`                   | the current copy, refreshed each time a dated pair is written            |

An export that finds the same grids in the same slots writes nothing and replies
`"changed": false`. If two different layouts arrive within the same second, the later pair gets
a suffix (`_2`, `_3`, ...).

Each JSON file holds:

| Field                                           | Meaning                                                                                                                                                                         |
| ----------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| `visit_name`, `instrument_name`, `generated_at` | which visit, which instrument, and when the Murfey server read ISPyB                                                                                                            |
| `slots`                                         | one entry per grid: `slot`, `sample_name`, `support`, `position_in_grid_box`, `grid_box_code`, `puck_code`, `comments`, and the ISPyB IDs `sample_id`, `grid_box_id`, `puck_id` |
| `shared_slots`                                  | slots claimed by more than one grid                                                                                                                                             |
| `file`                                          | the dated file this layout was written to                                                                                                                                       |
| `previous`                                      | the dated file it replaces, or `null` for the first                                                                                                                             |
| `changes`                                       | compared with `previous`: grids `added`, `removed`, `moved` to another slot, and `updated` (same slot, other details changed)                                                   |

The CSV holds the `slots` entries, one row per grid.

## Order of deployment

![Order of deployment](figures/deployment_order.svg)

- The schema must come first. With `BLSample.support` still at 50 characters, 801 of the 1,512
  descriptions the sample form can produce are too long: MariaDB rejects them in strict mode and
  cuts them short otherwise.
- SCAUP must follow Expeye, unless Expeye ignores fields it does not know; this has not been
  checked.
- Murfey can go at any time; `support` is simply empty until SCAUP sends it.

## Not covered

- **Physical swaps.** Murfey sees the layout registered in ISPyB. A grid swapped at the
  autoloader without SCAUP being updated is invisible to it, because grids carry no barcode.
- **Automatic exports.** An export happens when the endpoint is called. What should trigger it
  automatically (each new atlas for a slot, a timer while the session is active, or nothing) is
  not yet decided.
- **Schema agreement.** ISPyB table changes are agreed in the ISPyB collaboration before they
  are merged; that discussion has not started.
