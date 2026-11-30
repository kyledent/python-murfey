# Murfey: cassette layout export

This fork adds a way for Murfey to tell the microscope side which grid sits in which
autoloader cassette slot, using what sample shipping (SCAUP) registered in ISPyB, and to keep
a dated record each time that layout changes.

![Grid details from sample shipping to the microscope](figures/scheme_overview.svg)

In this fork:

- the **Murfey server** reads the grids of a visit that have a cassette slot from ISPyB and
  sends them to the instrument server;
- the **Murfey instrument server** writes them to a configured folder, adding a new dated pair
  of files only when the layout has changed.

![A visit's cassette layout history](figures/layout_history.svg)

## Documents

| Document                   | What it covers                                                                                   |
| -------------------------- | ------------------------------------------------------------------------------------------------ |
| [SCHEME.md](SCHEME.md)     | The whole scheme across the three forks: data path, files, deployment order, what is not covered |
| [CHANGES.md](CHANGES.md)   | What this fork changes, how it was tested, and how to try it                                     |
| [MANIFEST.md](MANIFEST.md) | Every figure, the function that draws it, and the command that regenerates it                    |

## Branches

| Branch                                                                                            | Purpose                                                                              |
| ------------------------------------------------------------------------------------------------- | ------------------------------------------------------------------------------------ |
| [`cassette-layout-export`](https://github.com/kyledent/python-murfey/tree/cassette-layout-export) | The change itself, kept ready for review                                             |
| [`ispyb-dev-stack`](https://github.com/kyledent/python-murfey/tree/ispyb-dev-stack)               | The change plus `dev-stack/`, a Docker Compose stack with ISPyB that demonstrates it |
| [`fork-figures`](https://github.com/kyledent/python-murfey/tree/fork-figures)                     | The change plus this folder                                                          |
