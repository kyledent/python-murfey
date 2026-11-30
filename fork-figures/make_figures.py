#!/usr/bin/env python3
"""
Figures for the fork-figures folders of the cassette layout and grid support work.

Writes SVG files that render on GitHub. The overview, export flow and deployment order
are shared by all three forks, with the given fork's part highlighted; each fork also
gets one figure of its own:

    python-murfey    layout_history.svg
    scaup-backend    support_text.svg
    ispyb-database   support_lengths.svg

Usage:
    python3 make_figures.py --fork python-murfey --out fork-figures/figures

Standard library only. The figures carry their own white background, so they read the
same on GitHub's light and dark themes.
"""

from __future__ import annotations

import argparse
import itertools
from collections import Counter
from html import escape
from pathlib import Path

FORKS = ("python-murfey", "scaup-backend", "ispyb-database")

# Sample form options, from scaup-frontend src/mappings/forms/sample.ts (4a9b8aa)
SUPPORT_MATERIALS = [
    "Quantifoil copper", "Quantifoil gold", "Quantifoil nickel",
    "Chameleon quantifoil active", "C-flat", "Au-flat", "UltrAuFoil", "HexAuFoil",
    "No Foil",
]  # fmt: skip
FOILS = [
    "Holey carbon", "Holey carbon + 2nm C", "Holey carbon + graphene oxide",
    "Holey carbon + graphene", "Multi-hole", "Holey carbon - square",
    "Gold foil on gold mesh",
]  # fmt: skip
MESHES = ["200", "300", "400"]
HOLES = ["R 0.6/1", "R 1.2/1.3", "R 2/1", "R 2/2", "R 3.5/1", "R 1/2", "R 1/4", "R 2/4"]
CURRENT_LIMIT = 50
PROPOSED_LIMIT = 255

SANS = "Helvetica, Arial, sans-serif"
MONO = "Menlo, Consolas, 'DejaVu Sans Mono', monospace"
INK = "#191919"
MUTED = "#5f6b7a"
LINE = "#7d8896"
BAND = "#f3f5f8"
FOCUS = "#257de0"
FOCUS_SOFT = "#e8f1fc"
EXTERNAL = "#8f98a5"
FITS = "#257de0"
TOO_LONG = "#f47230"


class Svg:
    def __init__(self, width: int, height: int, title: str, description: str):
        self.width, self.height = width, height
        self.title, self.description = title, description
        self.parts: list[str] = []

    def add(self, element: str):
        self.parts.append(element)

    def text(self, x, y, content, size=12, weight="normal", fill=INK, anchor="start",
             family=SANS, style="normal"):  # fmt: skip
        self.add(
            f'<text x="{x}" y="{y}" font-family="{family}" font-size="{size}" '
            f'font-weight="{weight}" font-style="{style}" fill="{fill}" '
            f'text-anchor="{anchor}">{escape(content)}</text>'
        )

    def rect(self, x, y, w, h, fill="#ffffff", stroke=LINE, width=1.2, radius=6,
             dash=None):  # fmt: skip
        dash_attr = f' stroke-dasharray="{dash}"' if dash else ""
        self.add(
            f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{radius}" '
            f'fill="{fill}" stroke="{stroke}" stroke-width="{width}"{dash_attr}/>'
        )

    def arrow(self, points, colour=INK, dash=None, both=False):
        marker = {INK: "ink", FOCUS: "focus", EXTERNAL: "external", LINE: "line"}[
            colour
        ]
        dash_attr = f' stroke-dasharray="{dash}"' if dash else ""
        start = f' marker-start="url(#arrow-{marker})"' if both else ""
        coords = " ".join(f"{x},{y}" for x, y in points)
        self.add(
            f'<polyline points="{coords}" fill="none" stroke="{colour}" '
            f'stroke-width="1.6"{dash_attr}{start} marker-end="url(#arrow-{marker})"/>'
        )

    def render(self) -> str:
        markers = "".join(
            f'<marker id="arrow-{name}" viewBox="0 0 10 10" refX="9" refY="5" '
            f'markerWidth="7" markerHeight="7" orient="auto-start-reverse">'
            f'<path d="M0,0 L10,5 L0,10 z" fill="{colour}"/></marker>'
            for name, colour in (
                ("ink", INK),
                ("focus", FOCUS),
                ("external", EXTERNAL),
                ("line", LINE),
            )
        )
        return (
            f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {self.width} '
            f'{self.height}" width="{self.width}" height="{self.height}" role="img" '
            f'aria-labelledby="t d">\n<title id="t">{escape(self.title)}</title>\n'
            f'<desc id="d">{escape(self.description)}</desc>\n<defs>{markers}</defs>\n'
            f'<rect width="{self.width}" height="{self.height}" fill="#ffffff"/>\n'
            + "\n".join(self.parts)
            + "\n</svg>\n"
        )


def box(svg: Svg, x, y, w, h, title, lines=(), kind="normal", mono_lines=False):
    """kind: normal, focus (this fork's change), external (not public), file"""
    if kind == "focus":
        svg.rect(x, y, w, h, fill=FOCUS_SOFT, stroke=FOCUS, width=2.2)
    elif kind == "external":
        svg.rect(x, y, w, h, fill="#ffffff", stroke=EXTERNAL, width=1.6, dash="6 4")
    else:
        svg.rect(x, y, w, h)
    title_y = y + 24 if lines else y + h / 2 + 5
    svg.text(x + w / 2, title_y, title, size=14, weight="bold", anchor="middle")
    for i, line in enumerate(lines):
        svg.text(
            x + w / 2, y + 44 + 16 * i, line, size=11.5, fill=MUTED, anchor="middle",
            family=MONO if mono_lines else SANS,
        )  # fmt: skip


def badge(svg: Svg, cx, y, label, focus):
    width = 7.2 * len(label) + 20
    svg.rect(cx - width / 2, y, width, 22, fill=FOCUS if focus else "#ffffff",
             stroke=FOCUS if focus else LINE, width=1.2, radius=11)  # fmt: skip
    svg.text(cx, y + 15, label, size=11.5, weight="bold",
             fill="#ffffff" if focus else MUTED, anchor="middle")  # fmt: skip


def heading(svg: Svg, title: str, subtitle: str):
    svg.text(30, 34, title, size=19, weight="bold")
    svg.text(30, 56, subtitle, size=12.5, fill=MUTED)


def legend(svg: Svg, x, y, fork):
    svg.rect(x, y - 12, 26, 16, fill=FOCUS_SOFT, stroke=FOCUS, width=2.2, radius=4)
    svg.text(x + 34, y + 1, f"changed in kyledent/{fork}", size=11.5, fill=MUTED)
    x2 = x + 260
    svg.rect(x2, y - 12, 26, 16, radius=4)
    svg.text(x2 + 34, y + 1, "changed in another fork, or unchanged", size=11.5,
             fill=MUTED)  # fmt: skip
    x3 = x2 + 300
    svg.rect(x3, y - 12, 26, 16, stroke=EXTERNAL, width=1.6, dash="6 4", radius=4)
    svg.text(x3 + 34, y + 1, "not public: change requested", size=11.5, fill=MUTED)


def scheme_overview(fork: str) -> Svg:
    svg = Svg(1280, 660, "Grid details from sample shipping to the microscope",
              "Users register grids in SCAUP, which pushes them through Expeye into "
              "ISPyB. At the microscope, the Murfey server reads the grids of the "
              "visit that have a cassette slot and sends the layout to the instrument "
              "server, which writes it to a folder on the microscope side.")  # fmt: skip
    heading(svg, "Grid details from sample shipping to the microscope",
            f"Highlighted: what kyledent/{fork} changes")  # fmt: skip

    svg.rect(16, 76, 1248, 250, fill=BAND, stroke="none", radius=10)
    svg.text(32, 100, "BEFORE THE SESSION: REGISTERING GRIDS", size=11, weight="bold",
             fill=MUTED)  # fmt: skip
    svg.rect(16, 342, 1248, 260, fill=BAND, stroke="none", radius=10)
    svg.text(32, 366, "DURING THE SESSION: AT THE MICROSCOPE", size=11, weight="bold",
             fill=MUTED)  # fmt: skip

    focus = {
        "scaup-backend": {"scaup"},
        "ispyb-database": {"ispyb"},
        "python-murfey": {"server", "instrument"},
    }[fork]
    kind = lambda name: "focus" if name in focus else "normal"  # noqa: E731

    box(svg, 30, 150, 180, 90, "SCAUP web UI",
        ["grid form: material, foil,", "mesh, hole, cassette slot"])  # fmt: skip
    box(svg, 300, 150, 210, 90, "SCAUP backend",
        ["pushes each shipment", "to ISPyB"], kind("scaup"))  # fmt: skip
    badge(svg, 405, 254, "sends support", "scaup" in focus)
    box(svg, 640, 150, 190, 90, "Expeye", ["ISPyB REST API", "(not public)"],
        "external")  # fmt: skip
    badge(svg, 735, 254, "must accept support", False)
    box(svg, 960, 140, 290, 330, "ISPyB", kind=kind("ispyb"))
    rows = [
        ("BLSample", True), ("name, location", False),
        ("subLocation = cassette slot", False), ("support = grid description", False),
        ("", False), ("Container", True), ("sessionId = the visit", False),
        ("parentContainerId = the puck", False),
    ]  # fmt: skip
    for i, (row, is_table) in enumerate(rows):
        svg.text(985 if is_table else 1001, 196 + 21 * i, row, size=12.5,
                 weight="bold" if is_table else "normal",
                 fill=INK if is_table else MUTED, family=MONO)  # fmt: skip
    badge(svg, 1105, 412, "support: 50 → 255 characters", "ispyb" in focus)

    box(svg, 30, 410, 200, 160, "Microscope-side folder", [
        "cassette_layout.json", "cassette_layout.csv",
        "cassette_layout_<time>.json", "cassette_layout_<time>.csv",
        "(one pair per change)",
    ], mono_lines=True)  # fmt: skip
    box(svg, 320, 420, 230, 110, "Murfey instrument server",
        ["compares with the current copy", "writes dated files on change"],
        kind("instrument"))  # fmt: skip
    box(svg, 640, 420, 220, 110, "Murfey server",
        ["export endpoint", "reads grids with a slot", "flags shared slots"],
        kind("server"))  # fmt: skip
    badge(svg, 590, 546, "export and dated history", "server" in focus)

    svg.arrow([(210, 195), (298, 195)])
    svg.text(254, 186, "grid details", size=11, fill=MUTED, anchor="middle")
    svg.arrow([(510, 195), (638, 195)])
    svg.text(574, 176, "name, location,", size=11, fill=MUTED, anchor="middle")
    svg.text(574, 189, "subLocation, support", size=11, fill=MUTED, anchor="middle")
    svg.arrow([(830, 195), (958, 195)], colour=EXTERNAL, dash="6 4")
    svg.text(894, 176, "writes", size=11, fill=MUTED, anchor="middle")
    svg.text(894, 189, "BLSample rows", size=11, fill=MUTED, anchor="middle")
    svg.arrow([(960, 450), (862, 450)])
    svg.text(911, 431, "grids with", size=11, fill=MUTED, anchor="middle")
    svg.text(911, 444, "a slot", size=11, fill=MUTED, anchor="middle")
    svg.arrow([(640, 475), (552, 475)])
    svg.text(596, 466, "layout", size=11, fill=MUTED, anchor="middle")
    svg.arrow([(320, 475), (232, 475)])
    svg.text(276, 466, "writes", size=11, fill=MUTED, anchor="middle")

    legend(svg, 32, 634, fork)
    return svg


def export_flow(fork: str) -> Svg:
    svg = Svg(980, 920, "One export of the cassette layout",
              "The Murfey server checks the request, reads the grids of the visit "
              "that have a cassette slot from ISPyB and sends them to the instrument "
              "server, which writes new dated files only if the layout has changed.")  # fmt: skip
    heading(svg, "One export of the cassette layout",
            "Triggered by a call to the export endpoint")  # fmt: skip
    murfey = fork == "python-murfey"
    process = "focus" if murfey else "normal"

    svg.rect(16, 76, 948, 470, fill=BAND, stroke="none", radius=10)
    svg.text(32, 100, "MURFEY SERVER", size=11, weight="bold", fill=MUTED)
    svg.rect(16, 560, 948, 340, fill=BAND, stroke="none", radius=10)
    svg.text(32, 584, "MURFEY INSTRUMENT SERVER", size=11, weight="bold", fill=MUTED)

    cx, x, w = 420, 170, 500
    sx, sw = 730, 220
    box(svg, x, 112, w, 56, "Export requested for a session", [
        "POST /instrument_server/visits/{visit}/sessions/{id}/cassette_layout",
    ], process, mono_lines=True)  # fmt: skip

    def decision(y, question):
        svg.rect(x, y, w, 50, fill="#ffffff", stroke=INK, width=1.6, radius=25)
        svg.text(cx, y + 30, question, size=13.5, weight="bold", anchor="middle")

    def side(y, title, line):
        svg.rect(sx, y, sw, 50, fill="#ffffff", stroke=LINE)
        svg.text(sx + sw / 2, y + 21, title, size=13, weight="bold", anchor="middle")
        svg.text(sx + sw / 2, y + 38, line, size=11.5, fill=MUTED, anchor="middle")

    def down(y1, y2, label=None):
        svg.arrow([(cx, y1), (cx, y2)])
        if label:
            svg.text(cx + 8, (y1 + y2) / 2 + 4, label, size=11, fill=MUTED)

    def right(y, label):
        svg.arrow([(x + w, y), (sx - 2, y)])
        svg.text((x + w + sx) / 2, y - 6, label, size=11, fill=MUTED, anchor="middle")

    down(168, 188)
    decision(190, "Does the visit belong to the session?")
    right(215, "no")
    side(190, "Refused", "visit does not match session")
    down(240, 268, "yes")
    decision(270, "Layout folder set and ISPyB reachable?")
    right(295, "no")
    side(270, "Refused", "the reply names what is missing")
    down(320, 348, "yes")
    box(svg, x, 350, w, 50, "Read the visit's grids that have a cassette slot",
        kind=process)  # fmt: skip
    down(400, 418)
    box(svg, x, 420, w, 50, "Note any slot claimed by more than one grid",
        kind=process)  # fmt: skip
    down(470, 488)
    box(svg, x, 490, w, 44, "Send the layout to the instrument server", kind=process)
    down(534, 608)
    decision(610, "Same grids in the same slots as the current copy?")
    right(635, "same")
    side(610, "Write nothing", "reply: changed = false")
    down(660, 688, "different")
    box(svg, x, 690, w, 92, "Write a dated pair of files", [
        "cassette_layout_<YYYYmmdd_HHMMSS>.json and .csv",
        "recording the previous file and what changed:",
        "grids added, removed, moved or edited",
    ], process)  # fmt: skip
    down(782, 808)
    box(svg, x, 810, w, 62, "Refresh the current copy",
        ["cassette_layout.json and .csv now hold this layout"], process)  # fmt: skip
    return svg


def deployment_order(fork: str) -> Svg:
    svg = Svg(1240, 300, "Order of deployment",
              "The ISPyB schema change goes first, then Expeye, then SCAUP; Murfey "
              "can be deployed at any point.")  # fmt: skip
    heading(svg, "Order of deployment",
            "Each step relies on the one before it")  # fmt: skip
    steps = [
        ("ispyb-database", "1  ISPyB schema", ["widen BLSample.support", "to 255 characters"],
         "First"),
        (None, "2  Expeye", ["accept support", "on samples"],
         "Before step 1: descriptions over 50 characters are rejected or cut"),
        ("scaup-backend", "3  SCAUP backend", ["send support", "when pushing a shipment"],
         "Before step 2: every push fails if Expeye rejects unknown fields"),
        ("python-murfey", "4  Murfey", ["export the layout", "with support"],
         "Any time: support stays empty until step 3"),
    ]  # fmt: skip
    for i, (repo, title, lines, note) in enumerate(steps):
        x = 30 + 305 * i
        kind = "external" if repo is None else ("focus" if repo == fork else "normal")
        box(svg, x, 90, 250, 80, title, lines, kind)
        label = "change request" if repo is None else f"kyledent/{repo}"
        badge(svg, x + 125, 184, label, repo == fork)
        if i:
            svg.arrow([(x - 55, 130), (x - 2, 130)])
        words, line, y = note.split(), "", 240
        for word in words:
            if len(line) + len(word) > 36:
                svg.text(x + 125, y, line, size=11.5, fill=MUTED, anchor="middle")
                line, y = "", y + 16
            line = f"{line} {word}".strip()
        svg.text(x + 125, y, line, size=11.5, fill=MUTED, anchor="middle")
    return svg


def layout_history(fork: str) -> Svg:
    svg = Svg(1180, 470, "A visit's cassette layout history",
              "Example from the development stack: the first export writes a dated "
              "pair; an unchanged export writes nothing; after one grid moved slot and "
              "another lost its slot in ISPyB, the next export writes a new pair that "
              "names the previous one and lists the changes.")  # fmt: skip
    heading(svg, "A visit's cassette layout history",
            "Example from the development stack, visit cm40001-1")  # fmt: skip
    svg.arrow([(40, 420), (1140, 420)], colour=LINE)
    svg.text(1140, 440, "time", size=11.5, fill=MUTED, anchor="end")

    box(svg, 40, 110, 330, 100, "cassette_layout_20261130_171607", [
        "6 grids in 5 slots",
        "slot 5 shared by two grids",
        "previous: none",
    ], "focus")  # fmt: skip
    svg.arrow([(205, 210), (205, 412)], colour=LINE, dash="3 4")
    svg.text(213, 400, "first export", size=11, fill=MUTED)

    svg.rect(430, 120, 250, 80, stroke=EXTERNAL, dash="6 4")
    svg.text(555, 148, "Second export", size=13.5, weight="bold", anchor="middle")
    svg.text(
        555, 168, "same grids, same slots:", size=11.5, fill=MUTED, anchor="middle"
    )
    svg.text(555, 185, "nothing written", size=11.5, fill=MUTED, anchor="middle")
    svg.arrow([(555, 200), (555, 412)], colour=LINE, dash="3 4")
    svg.text(563, 400, "unchanged", size=11, fill=MUTED)

    box(svg, 740, 110, 400, 132, "cassette_layout_20261130_171616", [
        "5 grids in 5 slots",
        "previous: cassette_layout_20261130_171607.json",
        "moved: apoferritin-2, slot 2 → 6",
        "removed: GroEL-1, was in slot 5",
        "added: none · edited: none",
    ], "focus")  # fmt: skip
    svg.arrow([(790, 242), (790, 412)], colour=LINE, dash="3 4")
    svg.text(798, 400, "after the ISPyB change", size=11, fill=MUTED)

    svg.arrow([(940, 110), (940, 88), (205, 88), (205, 108)], colour=FOCUS)
    svg.text(572, 82, "previous", size=11.5, weight="bold", fill=FOCUS, anchor="middle")

    svg.rect(860, 310, 280, 40, fill="#ffffff", stroke=INK, width=1.4)
    svg.text(1000, 335, "cassette_layout.json: current copy", size=12, anchor="middle",
             family=MONO)  # fmt: skip
    svg.arrow([(1000, 310), (1000, 244)], colour=INK)
    svg.text(1008, 282, "same content as", size=11, fill=MUTED)
    return svg


def support_text(fork: str) -> Svg:
    svg = Svg(1240, 420, "How SCAUP writes a grid's support",
              "The material, foil, mesh and hole size from the sample form are joined "
              "into one line for BLSample.support. Records saved before the form "
              "renamed its fields in October 2024 are read with their old keys.")  # fmt: skip
    heading(svg, "How SCAUP writes a grid's support",
            "Sample details → BLSample.support, sent in every shipment push")  # fmt: skip

    def card(x, y, title, rows, note=None):
        svg.rect(x, y, 380, 56 + 20 * len(rows))
        svg.text(x + 16, y + 24, title, size=13.5, weight="bold")
        for i, (key, value, comment) in enumerate(rows):
            yy = y + 48 + 20 * i
            svg.text(x + 16, yy, f"{key}: {value}", size=12, family=MONO)
            if comment:
                svg.text(x + 364, yy, comment, size=11, fill=MUTED, anchor="end",
                         style="italic")  # fmt: skip

    card(30, 90, "Sample form since 2024-10-11", [
        ("supportMaterial", '"Quantifoil gold"', None),
        ("foil", '"Holey carbon"', None),
        ("mesh", '"300"', None),
        ("hole", '"R 1.2/1.3"', None),
    ])  # fmt: skip
    card(30, 240, "Saved before 2024-10-11 (not migrated)", [
        ("foil", '"Quantifoil gold"', "the material"),
        ("film", '"Holey carbon"', "the foil"),
        ("mesh", '"300"', None),
        ("hole", '"R 1.2/1.3"', None),
    ])  # fmt: skip

    box(svg, 500, 160, 300, 160, "build_support()", [
        "old keys used when 'film' is present",
        "blank fields left out",
        "' mesh' after the mesh number",
        "parts joined with ', '",
        "no grid fields: null",
    ], "focus" if fork == "scaup-backend" else "normal")  # fmt: skip
    svg.arrow([(410, 160), (455, 160), (455, 220), (498, 220)])
    svg.arrow([(410, 310), (455, 310), (455, 260), (498, 260)])

    svg.rect(860, 175, 350, 130)
    svg.text(876, 200, "BLSample.support", size=13.5, weight="bold", family=MONO)
    svg.text(876, 228, '"Quantifoil gold, Holey carbon,', size=12, family=MONO)
    svg.text(876, 246, ' 300 mesh, R 1.2/1.3"', size=12, family=MONO)
    svg.text(876, 276, "up to 79 characters with today's", size=11.5, fill=MUTED)
    svg.text(876, 292, "options: needs the wider column", size=11.5, fill=MUTED)
    svg.arrow([(800, 240), (858, 240)])
    return svg


def description_lengths() -> Counter:
    return Counter(
        len(f"{material}, {foil}, {mesh} mesh, {hole}")
        for material, foil, mesh, hole in itertools.product(
            SUPPORT_MATERIALS, FOILS, MESHES, HOLES
        )
    )


def support_lengths(fork: str) -> Svg:
    lengths = description_lengths()
    total = sum(lengths.values())
    fits = sum(n for length, n in lengths.items() if length <= CURRENT_LIMIT)
    longest = max(lengths)
    svg = Svg(980, 470, "Length of grid descriptions",
              f"Of {total} possible descriptions from the sample form, {fits} fit in "
              f"the current {CURRENT_LIMIT}-character column and {total - fits} do "
              f"not; the longest is {longest} characters.")  # fmt: skip
    heading(svg, "Length of grid descriptions",
            f"All {total} combinations of the sample form's material, foil, mesh and "
            f"hole options")  # fmt: skip

    left, right, top, bottom = 80, 940, 110, 400
    x_min, x_max = 30, 85
    y_max = max(lengths.values())
    step = 20
    y_top = (int(y_max * 1.4) // step + 1) * step  # headroom for the labels
    sx = lambda v: left + (v - x_min) / (x_max - x_min) * (right - left)  # noqa: E731
    sy = lambda v: bottom - v / y_top * (bottom - top)  # noqa: E731

    for tick in range(0, y_top + 1, step):
        svg.add(f'<line x1="{left}" x2="{right}" y1="{sy(tick)}" y2="{sy(tick)}" '
                f'stroke="#e6e9ee" stroke-width="1"/>')  # fmt: skip
        svg.text(left - 8, sy(tick) + 4, str(tick), size=11, fill=MUTED, anchor="end")
    for tick in range(30, x_max + 1, 10):
        svg.text(sx(tick), bottom + 18, str(tick), size=11, fill=MUTED, anchor="middle")
    svg.text((left + right) / 2, bottom + 40, "Characters", size=12, fill=MUTED,
             anchor="middle")  # fmt: skip
    svg.text(24, (top + bottom) / 2, "Combinations", size=12, fill=MUTED,
             anchor="middle")  # fmt: skip
    svg.parts[-1] = svg.parts[-1].replace(
        "<text ", f'<text transform="rotate(-90 24 {(top + bottom) / 2})" ', 1
    )

    bar = (right - left) / (x_max - x_min) - 2
    for length, count in sorted(lengths.items()):
        colour = FITS if length <= CURRENT_LIMIT else TOO_LONG
        x = sx(length) - bar / 2
        svg.add(f'<rect x="{x:.1f}" y="{sy(count):.1f}" width="{bar:.1f}" '
                f'height="{bottom - sy(count):.1f}" rx="2" fill="{colour}"/>')  # fmt: skip
    svg.add(f'<line x1="{left}" x2="{right}" y1="{bottom}" y2="{bottom}" '
            f'stroke="{LINE}" stroke-width="1"/>')  # fmt: skip

    limit_x = sx(CURRENT_LIMIT + 0.5)
    svg.add(f'<line x1="{limit_x}" x2="{limit_x}" y1="{top - 10}" y2="{bottom}" '
            f'stroke="{INK}" stroke-width="1.4" stroke-dasharray="5 4"/>')  # fmt: skip
    svg.text(limit_x - 8, top + 4, f"current limit: {CURRENT_LIMIT}", size=12,
             weight="bold", anchor="end")  # fmt: skip
    svg.text(right, top + 4, f"proposed limit: {PROPOSED_LIMIT}, off this scale", size=12,
             weight="bold", anchor="end")  # fmt: skip
    fits_label = f"{fits} fit"
    swatch_x = (
        limit_x - 8 - 6 * len(fits_label) - 18
    )  # text is about 6 px per character
    svg.rect(swatch_x, top + 34, 12, 12, fill=FITS, stroke="none", radius=2)
    svg.text(limit_x - 8, top + 45, fits_label, size=12.5, fill=INK, anchor="end")
    svg.rect(limit_x + 8, top + 34, 12, 12, fill=TOO_LONG, stroke="none", radius=2)
    svg.text(limit_x + 26, top + 45, f"{total - fits} are longer, up to {longest}",
             size=12.5, fill=INK)  # fmt: skip
    return svg


FIGURES = {
    "scheme_overview.svg": scheme_overview,
    "export_flow.svg": export_flow,
    "deployment_order.svg": deployment_order,
}
FORK_FIGURES = {
    "python-murfey": {"layout_history.svg": layout_history},
    "scaup-backend": {"support_text.svg": support_text},
    "ispyb-database": {"support_lengths.svg": support_lengths},
}


def main():
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("--fork", required=True, choices=FORKS)
    parser.add_argument("--out", required=True, type=Path)
    args = parser.parse_args()

    args.out.mkdir(parents=True, exist_ok=True)
    for name, make in {**FIGURES, **FORK_FIGURES[args.fork]}.items():
        (args.out / name).write_text(make(args.fork).render(), encoding="utf-8")
        print(f"wrote {args.out / name}")

    lengths = description_lengths()
    total = sum(lengths.values())
    fits = sum(n for length, n in lengths.items() if length <= CURRENT_LIMIT)
    print(
        f"descriptions: {total}; fit in {CURRENT_LIMIT}: {fits}; longer: "
        f"{total - fits}; longest: {max(lengths)}; shortest: {min(lengths)}"
    )


if __name__ == "__main__":
    main()
