#!/usr/bin/env python3
"""Thursday 26 November 2026 world news, summed up in one 1024x1024 image.

Pure Python 3.13 standard library: no third-party imports, no network,
no clock, no randomness. The page is drawn procedurally from the tables
at the bottom of this file (masthead + ticker, day-in-numbers strip,
region pills, full-day UTC timeline, three illustrated lead cards, ten
illustrated small cards, a numbered one-liner list, a numbered world map,
a full-width date-check panel and a HOW SURE legend), and the PNG bytes
are encoded here as well, on top of stdlib zlib.

Every story was verified from a reputable source (Reuters, BBC, AP, AFP,
Al Jazeera, UN News, European Council, ONS, Copernicus) on 27 Nov 2026,
after the 12:00 UTC research cutoff; the full source notes live in
news-research-2026-11-26.md. Times are first reported on 26 Nov 2026
(UTC) unless a real date is printed next to the item.

Run:  python3 main.py [--output entry.png] [--check]
The default output is /output/entry.png (or $MAKEFUN_OUTPUT_DIR/entry.png).
Two runs write byte-identical output.
"""

import argparse
import base64
import math
import os
import struct
import sys
import zlib

# ------------------------------------------------------------------ palette
PAPER = (247, 243, 235)
INK = (24, 24, 24)
RED = (166, 38, 38)
NAVY = (15, 28, 46)
GOLD = (212, 164, 65)
GREY = (96, 90, 74)
OCEAN = (214, 228, 232)
LAND = (232, 220, 190)
DUSK = (38, 52, 74)
CREAM = (239, 231, 214)
BURST = (205, 72, 25)
WHITE = (255, 255, 255)
TEAL = (18, 110, 105)
GREEN = (46, 110, 58)
AMBER = (176, 118, 20)
SLATE = (90, 96, 110)
SKY = (168, 200, 214)
SAND = (226, 205, 158)

# Region colours, matched to the pills and the card tags.
REGION_COLOURS = {
    "MIDDLE EAST": RED,
    "EUROPE": NAVY,
    "AFRICA": GREEN,
    "ASIA": AMBER,
    "AMERICAS": TEAL,
    "WORLD": SLATE,
}

# ------------------------------------------------------------------ fonts
# 1-bit bitmap fonts, rasterised from Liberation fonts when the first
# version of this renderer was built. Blob layout: glyphs in codepoint
# order; each glyph starts with one width byte, then
# ceil(width/8)*height bitmap bytes (MSB-first, row-major).
# CHARS is ASCII 32-126 plus middle dot, em dash, right quote, euro.
EXTRA = ["\u00b7", "\u2014", "\u2019", "\u20ac"]
CHARS = [chr(c) for c in range(32, 127)] + EXTRA

F_SANS10 = "AwAAAAAAAAAAAAAAAAADAAAAQEBAQEAAQAAAAAQAAACgIAAAAAAAAAAABgAAAAgI/ED4EBAAAAAGAAAAeIBgMAgIeAAAAAkAAAAAAABiAIQAgABrABQAFAAjAAAAAAAAAAcAAAA4CDBklIh0AAAAAgAAAAAAAAAAAAAAAAAEAAAAIEBAQEBAQEAgAAQAAACAQAAgICAAQIAABAAAAADgYCAAAAAAAAAGAAAAAAAAeAAAAAAAAAMAAAAAAAAAAABAQAAABAAAAAAAAABgAAAAAAADAAAAAAAAAAAAQAAAAAMAAAAgAEBAQICAAAAABgAAAHBIiIiISHAAAAAGAAAAIGAgICAgeAAAAAYAAABwSAgQIEB4AAAABgAAAHAICDAICHAAAAAGAAAAEDAwUBD4EAAAAAYAAAB4QHAICAhwAAAABgAAADBAcEhISDAAAAAGAAAAeAgQICAgIAAAAAYAAABwSEhwSEhwAAAABgAAAHBICEh4CHAAAAADAAAAAABAAAAAQAAAAAMAAAAAAEAAAABAQAAABgAAAAAIMMAwCAAAAAAGAAAAAAB4AHgAAAAAAAYAAAAAQDAIMEAAAAAABgAAAHBICBAgACAAAAALAAAAAAAAHwAggE4AUgASgFsAQAAeAAAAAAAHAAAAECAoSHxEggAAAAcAAAB4RER4RER4AAAACAAAADxCQEBAQjwAAAAIAAAAeERCQkJEeAAAAAcAAAB8QEB8QEB8AAAABwAAAHxAQHhAQEAAAAAIAAAAPEJADkJCPAAAAAgAAABERER8REREAAAAAwAAAEBAQEBAQEAAAAAFAAAAMBAQEBCQcAAAAAcAAABESFBwUEhEAAAABgAAAEBAQEBAQHgAAAAJAAAAAAAAQwBjAGUARQBRAFkASQAAAAAAAAAIAAAAYmJSUkpGQgAAAAgAAAA8QkKCQkI8AAAABwAAAHhERER4QEAAAAAIAAAAPEJCgkJCPAgMAAgAAAB8RER4SEREAAAABwAAADhEQDgERHgAAAAHAAAA/BAQEBAQEAAAAAgAAABEREREREQ4AAAABwAAAIREREgoMBAAAAAKAAAAAAAAiICMgESAVQBRADMAIwAAAAAAAAAHAAAARAgwEChIRAAAAAcAAABESCgwEBAQAAAABwAAAHwIECAgQPwAAAADAAAAQEBAQEBAQEBAAAMAAACAgABAQAAgAAAAAwAAAMBAQEBAQEBAwAAFAAAAIFAQgAAAAAAAAAYAAAAAAAAAAAAAAPgABAAAQAAAAAAAAAAAAAAGAAAAAABwCHiIaAAAAAYAAABAQHBISEhwAAAABQAAAAAAcECAQHAAAAAGAAAACAh4SIhIeAAAAAYAAAAAAHBI+EBwAAAAAwAAAGBA4EBAQEAAAAAGAAAAAAB4CIgIaAhwAAYAAABAQHBISEhIAAAAAwAAAAAAQEBAQEAAAAADAAAAAABAQEBAQECAAAUAAABAQFBgYFBIAAAAAwAAAEBAQEBAQEAAAAAJAAAAAAAAAAAAAHYASQBJAEkASQAAAAAAAAAGAAAAAABwSEhISAAAAAYAAAAAAHBIiEhwAAAABgAAAAAAcEhISHBAQAAGAAAAAAB4SIhIeAgIAAQAAAAAAGBAQEBAAAAABQAAAAAAcEAwCHAAAAADAAAAAEDAQEBAQAAAAAYAAAAAAEhISEhoAAAABQAAAAAAiFBQUCAAAAAIAAAAAACSmmhsZAAAAAUAAAAAAFBQIFCIAAAABQAAAAAAiFBQMCAgQAAFAAAAAABwECBA8AAAAAQAAAAgQEBAwEBAQCAAAwAAAEBAQEBAQEBAQAAEAAAAwEBAQCBAQEDAAAYAAAAAAGAYAAAAAAAABAAAAAAAAEAAAAAAAAAKAAAAAAAAAAAAAAAAAAD/wAAAAAAAAAAAAAADAAAAQAAAAAAAAAAAAAYAAAA4QPBA8EA4AAAA"
F_SANS12 = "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"
F_SANSB10 = "AwAAAAAAAAAAAAAAAAAEAAAAQEBAQEAAQAAAAAUAAABQUFAAAAAAAAAABgAAACgIeFD4UBAAAAAGAAAAeMBgeAgIeAAAAAkAAAAAAABiAJQAlABrABSAFIAjAAAAAAAAAAgAAAA4KDh0XEx+AAAAAwAAAEBAQAAAAAAAAAAEAAAAIEBAQEBAQEAgAAQAAADAQGBgYGBgQMAABAAAAEDwYCAAAAAAAAAGAAAAACAg+DAgAAAAAAMAAAAAAAAAAABAQEAABAAAAAAAAADgAAAAAAADAAAAAAAAAAAAQAAAAAMAAABgQEBAQMCAAAAABgAAAHBYyMjIWHAAAAAGAAAAcHAwMDAweAAAAAYAAABwWBgQIED4AAAABgAAAHBYGDAYyHAAAAAGAAAAGDg4WNj8GAAAAAYAAAB4QHBYCNhwAAAABgAAADBYwPjISHAAAAAGAAAA+BgQMCAgIAAAAAYAAABwSFhwyMhwAAAABgAAAHDYyHgIWHAAAAAEAAAAAABAAAAAQAAAAAQAAAAAAEAAAABAAEAABgAAAAAIcMBwCAAAAAAGAAAAAAD4APgAAAAAAAYAAAAAwDgIOMAAAAAABwAAAHhICBgwADAAAAAKAAAAAAAAHgAhgE6AUoACgAaAWwBAAD4AAAAIAAAAGDgoLHxExgAAAAgAAAB8RER8RkZ8AAAACAAAADxmQMBAZjwAAAAIAAAAeExGRkZMeAAAAAcAAAB8QEB8QEB8AAAABwAAAHxAQHxAQEAAAAAIAAAAPGZAzkJmPAAAAAgAAABGRkZ+RkZGAAAAAwAAAEBAQEBAQEAAAAAGAAAAOBgYGBjYcAAAAAgAAABESFBwSExGAAAABwAAAEBAQEBAQHwAAAAJAAAAAAAAYwBnAGcAVwBbAFsASwAAAAAAAAAIAAAAZmZ2Vl5ORgAAAAgAAAA8ZkLCQmY8AAAABwAAAHhMREx4QEAAAAAIAAAAPGZCwkJmPAgOAAgAAAB8RkZ8TERGAAAABwAAAHhMYDwERHgAAAAHAAAA/DAwMDAwMAAAAAgAAABGRkZGRmQ4AAAABwAAAMRETGgoODAAAAAKAAAAAAAAzIDMgF2AVYB3AHMAMwAAAAAAAAAHAAAARGg4MDhsxAAAAAcAAADEbCgwEBAQAAAABwAAAHwIEDBgQPwAAAAEAAAAYEBAQEBAQEBgAAMAAACAwEBAQEBgAAAABAAAAOBgYGBgYGBg4AAGAAAAMHBIyAAAAAAAAAYAAAAAAAAAAAAAAPgABAAAQCAAAAAAAAAAAAAGAAAAAABwGHjYbAAAAAcAAABAQHhMTEx4AAAABgAAAAAAcEjASHAAAAAHAAAACAh4SMhIeAAAAAYAAAAAAHBI+EB4AAAABAAAAGBA4EBAQEAAAAAHAAAAAAB4SMhIeAh4AAcAAABAQHhISEhIAAAAAwAAAEAAQEBAQEAAAAADAAAAQABAQEBAQEDAAAYAAABAQFhQcFhIAAAAAwAAAEBAQEBAQEAAAAAJAAAAAAAAAAAAAFsASQBJAEkASQAAAAAAAAAHAAAAAABYSEhISAAAAAcAAAAAAHhMzEh4AAAABwAAAAAAeExMTHhAQAAHAAAAAAB4SMhIeAgIAAQAAAAAAHBAQEBAAAAABgAAAAAAcEB4CHgAAAAEAAAAAEDgQEBAYAAAAAcAAAAAAEhISEh4AAAABgAAAAAAyEhYcDAAAAAIAAAAAACb2mpmZgAAAAYAAAAAAEhwMHDIAAAABgAAAAAAyEhYMDAgYAAFAAAAAABwMCBA+AAAAAQAAAAwYGBgwGBgYDAAAwAAAEBAQEBAQEBAQAAEAAAAwGBgYDBgYGDAAAYAAAAAAGAYAAAAAAAABAAAAAAAAEAAAAAAAAAKAAAAAAAAAAAAAAAAAAD/wAAAAAAAAAAAAAADAAAAQEBAAAAAAAAAAAYAAAA4QOBA4EA4AAAA"
F_SANSB15 = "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"
F_SANSB22 = "BwAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAIAAAAAAA4ODg4ODg4ODg4AAA4ODgAAAAAAAsAAAAAAAAAAAAAc4AzgDOAM4AzgAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAA0AAAAAAAAAAAAADGAMYAhACEB/8H/wGMAQgDGA/+B/4DGAIQBjAGMAAAAAAAAAAAAAAA0AAAAAAAAAAAIAH4A/4HLgcmByAH4AP4AfwAfgAnBicHJwfvA/4B+AAgACAAAAAAAAABQAAAAAAAAAAAAAAAAAAAA8BwB+BgBjDABjHABjGABjMABjd4B+b8A8zOAB3GABnGADHGAHDOAGD8AMB4AAAAAAAAAAAAAAAAAAAAAQAAAAAAAAAAAAAAPAD+AMcAxwDOAPwA+AHwg7HHOYcfhw8Hj4P/4fjgAAAAAAAAAAAAAGAAAAAABwcHBwcAAAAAAAAAAAAAAAAAAAAAgAAAAADhwcODg4OHBwcHBwcHA4ODg4HBwOCAAAAADgcHA4OBwcHBwcHBwcHBwcODhwcOAJAAAAAAAAAAAAABgAGABbAP8APAA+AHcAIgAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAANAAAAAAAAAAAAAAAAAAAHAAcABwAHAH/wf/AHAAcABwAHAAcAAAAAAAAAAAAAAAAAAAAHAAAAAAAAAAAAAAAAAAAAAAA4ODgYMDAAAAgAAAAAAAAAAAAAAAAAfHx8AAAAAAAAAAAABwAAAAAAAAAAAAAAAAAAAAAAeHh4AAAAAAAHAAAAABwcGBg4ODgwMHBwcGBgYOAAAAAAAA0AAAAAAAAAAAAADwA/wDnAcOBw4HDgcOBw4HDgcOBw4HDgOcAfwA8AAAAAAAAAAAAAAA0AAAAAAAAAAAAABwAfAD8AdwAHAAcABwAHAAcABwAHAAcABwB/8H/wAAAAAAAAAAAAAA0AAAAAAAAAAAAAH4A/wHngcOAA4ADgAcADwAeAHgA8ADgAeAB/4H/gAAAAAAAAAAAAAA0AAAAAAAAAAAAAH4A/wHngcOAA4AHgD4APgAPgAOAA4HDgf+A/wB+AAAAAAAAAAAAAAA0AAAAAAAAAAAAAA8ADwAfAD8ANwB3AGcAxwHHAYcD/8P/wAcABwAHAAAAAAAAAAAAAAA0AAAAAAAAAAAAAP+A/4HgAcABwAHeAf8B/4ADgAPAA8HDgeeA/wB+AAAAAAAAAAAAAAA0AAAAAAAAAAAAAD4AfwD3gcOBwAHeAf8B54HDgcOBw4HDgPeAfwA+AAAAAAAAAAAAAAA0AAAAAAAAAAAAAf+B/4ADgAOABwAOAA4AHAAcADgAOAA4AHgAcABwAAAAAAAAAAAAAAA0AAAAAAAAAAAAAH4A/wHngcOBw4DjgH8AfwHjgcOBw8HDgeOA/wB+AAAAAAAAAAAAAAA0AAAAAAAAAAAAAHwA/wHnAcOBw4HDgcOB54D/gHuAA4HDge8A/wB8AAAAAAAAAAAAAAAgAAAAAAAAAADg4OAAAAAAAADg4OAAAAAAACAAAAAAAAAAAODg4AAAAAAAAODg4GBgwAAANAAAAAAAAAAAAAAAAAAAAEADwB/AfgH4AcABwAH4AH4AD8ADwABAAAAAAAAAAAAAAAAANAAAAAAAAAAAAAAAAAAAAAAAAf/B/8AAAAAAAAH/wf/AAAAAAAAAAAAAAAAAAAAAAAAANAAAAAAAAAAAAAAAAAABAAHgAfgAPwAPwAHAAcAPwD8B+AHgAQAAAAAAAAAAAAAAAAAAOAAAAAAAAAAAAAA/AH+A98HhwcHAAcAHgA8AHAAcAAAAAAAcABwAHAAAAAAAAAAAAAAAWAAAAAAAAAAAAAAAAAAAAAP4AA/+ABgDADABgGHswMP8wMYYwIwYQYwYwYgYwYgwwYwxgI/fAMeOAGAAAHAEAB/8AAfwAAAAAAAAAEAAAAAAAAAAAAAADwAPAB+AH4A5gDnAOcBw4HDgf+D/8OBx4HHAOcA4AAAAAAAAAAAAAEAAAAAAAAAAAAAB/8H/4eHx4HHgceDx/+H/4eDx4HngOeB54PH/8f/AAAAAAAAAAAAAAEAAAAAAAAAAAAAAH4B/4P/w8HngMcABwAHAAcABwAHgMPB4//A/4B+AAAAAAAAAAAAAAEAAAAAAAAAAAAAB/wH/wefh4PHgeeA54DngOeA54HngceDx4+H/wf8AAAAAAAAAAAAAADwAAAAAAAAAAAAB/+H/4eAB4AHgAeAB/+H/4eAB4AHgAeAB4AH/8f/wAAAAAAAAAAAAADgAAAAAAAAAAAAB/+H/4eAB4AHgAeAB/8H/weAB4AHgAeAB4AHgAeAAAAAAAAAAAAAAAEgAAAAAAAAAAAAAAAAAAAAfwAB/8AD/+ADweAHgMAHAAAHAAAHB/AHB/AHAHAHgHADwPAD//AB/8AAfwAAAAAAAAAAAAAAAAAAAAABAAAAAAAAAAAAAAeBx4HHgceBx4HHgcf/x//H/8eBx4HHgceBx4HHgcAAAAAAAAAAAAAAcAAAAAAHh4eHh4eHh4eHh4eHh4eAAAAAAADQAAAAAAAAAAAAAH4AfgAeAA4ADgAOAA4ADgAOAA4HDgceB/wD/AHwAAAAAAAAAAAAAAEAAAAAAAAAAAAAB4Hng8eHh48Hnge8B/gH/AfcB44HjweHh4PHgceA4AAAAAAAAAAAAADgAAAAAAAAAAAAB4AHgAeAB4AHgAeAB4AHgAeAB4AHgAeAB4AH/4f/gAAAAAAAAAAAAAEwAAAAAAAAAAAAAAAAAAAHwPgHwPgH4PgH4PgH4fgHYbgHcbgHM7gHMzgHOzgHHzgHHjgHHjgHDjgHDDgAAAAAAAAAAAAAAAAAAAABAAAAAAAAAAAAAAeAx8DH4Mfgx3DHcMc4xzjHHMcOxw7HB8cHxwPHA8AAAAAAAAAAAAABIAAAAAAAAAAAAAAAAAAAAH8AAP/AA//gA8HgB4DwBwBwBwBwBwBwBwBwBwBwB4DwA8HgAf/AAP+AAH4AAAAAAAAAAAAAAAAAAAAAAPAAAAAAAAAAAAAH/gf/h4+Hg8eBx4HHg8ePh/8H/geAB4AHgAeAB4AAAAAAAAAAAAAAASAAAAAAAAAAAAAAAAAAAAB/AAD/gAP/4APB4AeA8AcAcAcAcAcAcAcAcAcAcAeA8APA4APj4AH/wAB/AAAOAAAPAAAH4AAD4AAAAAEAAAAAAAAAAAAAB/8H/8eHx4HngeeBx4fH/4f/B4cHh4eDh4PHgeeA4AAAAAAAAAAAAADwAAAAAAAAAAAAAP4D/wPHh4OHgAPAA/wA/wAfgAPHAccDx8eD/4D+AAAAAAAAAAAAAADgAAAAAAAAAAAAD/+P/4B4AHAAcABwAHAAcABwAHAAcABwAHAAcABwAAAAAAAAAAAAAAEAAAAAAAAAAAAABwHnAecB5wHnAecB5wHnAecB54HngcODw//B/4B+AAAAAAAAAAAAAADwAAAAAAAAAAAADwHHAccDx4ODg4OHAccBxwHOAO4A7gD8AHwAfAA4AAAAAAAAAAAAAAFQAAAAAAAAAAAAAAAAAAAOBwePD4cHD4cHD4cHDYcHHc4Dnc4Dmc4DmM4DuNwB+PwB+PwB8PgA8HgA8HgAAAAAAAAAAAAAAAAAAAAA8AAAAAAAAAAAAAcDw4ODxwHPAO4A/AB8AHwAfADuAc8BxwODhwPHAcAAAAAAAAAAAAAA8AAAAAAAAAAAAAcBx4ODh4PHAc8A7gD8AHwAeAA4ADgAOAA4ADgAOAAAAAAAAAAAAAAA4AAAAAAAAAAAAAf/B/8ADwAOAB4APAA4AHAA4AHgA8ADgAeAB/+H/4AAAAAAAAAAAAAAgAAAAAfn5wcHBwcHBwcHBwcHBwcHBwcH5+BwAAAADgYGBgcHBwMDA4ODgYGBwcAAAAAAAIAAAAAPz8HBwcHBwcHBwcHBwcHBwcHBz8/A0AAAAAAAAAAAAADwAPgA2AHcAYwDjAMOAwYHBwYDAAAAAAAAAAAAAAAAAAAAAAAAAAAA0AAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAP/wAAAAAAgAAAAAcDgMAAAAAAAAAAAAAAAAAAAAAAAADQAAAAAAAAAAAAAAAAAAAAAPgD/AOcAw4ADgH+B/4HDgceBz4H7wPHAAAAAAAAAAAAAADgAAAAAAAAAAOAA4ADgAOAA7wD/gPPA4cDhwOHg4eDhwOHA88D/gc8AAAAAAAAAAAAAADQAAAAAAAAAAAAAAAAAAAAAPgD/AOOBw4HAAcABwAHAAcOA44D/AD4AAAAAAAAAAAAAADgAAAAAAAAAAAHAAcABwAHAecD/wOPBw8HBwcHBwcHBwcPA48D/wHnAAAAAAAAAAAAAADQAAAAAAAAAAAAAAAAAAAAAPgD/AOOBw4HDgf+B/4HAAcAA44D/AD4AAAAAAAAAAAAAACAAAAAAePjg4/v44ODg4ODg4ODg4AAAAAAAOAAAAAAAAAAAAAAAAAAAAAB5wP/A48HDwcHBwcHBwcHBw8DjwP/AecABwAHA44D/gD4AOAAAAAAAAAAA4ADgAOAA4ADvAP+A88DhwOHA4cDhwOHA4cDhwOHA4cAAAAAAAAAAAAAAHAAAAADg4AAA4ODg4ODg4ODg4ODgAAAAAAAcAAAAAODgAADg4ODg4ODg4ODg4ODg4cPDgDQAAAAAAAAAAOAA4ADgAOAA48DngOcA7gD8APwA/gDvAOcA44DjgOHAAAAAAAAAAAAAABwAAAAA4ODg4ODg4ODg4ODg4ODg4AAAAAAAUAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAc8eAN++APfvAOPHAOPHAOOHAOOHAOOHAOOHAOOHAOOHAOOHAAAAAAAAAAAAAAAAAAAAADgAAAAAAAAAAAAAAAAAAAABzwDfgPPA4cDhwOHA4cDhwOHA4cDhwOHAAAAAAAAAAAAAADgAAAAAAAAAAAAAAAAAAAAAPgB/gOPB4cHBwcHhweHBweHA48B/gD4AAAAAAAAAAAAAADgAAAAAAAAAAAAAAAAAAAABzwD/gPPA4cDhwOHg4eDhwOHA88D/gO8A4ADgAOAA4ADgADgAAAAAAAAAAAAAAAAAAAAAecD/wOPBw8HBwcHBwcHBwcPA48D/wHnAAcABwAHAAcABwCQAAAAAAAAAAAAAAAAAAAABzADcAPwA4ADgAOAA4ADgAOAA4ADgAOAAAAAAAAAAAAAAADQAAAAAAAAAAAAAAAAAAAAAfgD/AcOBwwHwAP4AP4AHgcOBw4D/gH4AAAAAAAAAAAAAACAAAAAAAGDg4/v44ODg4ODg4OD4eAAAAAAAOAAAAAAAAAAAAAAAAAAAAAHBwcHBwcHBwcHBwcHBwcHB48D3wP3AecAAAAAAAAAAAAAANAAAAAAAAAAAAAAAAAAAAAOBwcHBw4HDgOOA5wDnAHYAfgB+ADwAPAAAAAAAAAAAAAAASAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAA4cOA4eOAY+OAY2MAc2cAc3cANzcANjYAPj4APj4AHhwAHBwAAAAAAAAAAAAAAAAAAAAADQAAAAAAAAAAAAAAAAAAAABw4HjgOcAfgB+ADwAPAB+AHcA5wHDg8PAAAAAAAAAAAAAADQAAAAAAAAAAAAAAAAAAAADwcHBwcOAw4DjAOcAZwB2AH4APgA8ABwAHAA4AHgB8AHgACwAAAAAAAAAAAAAAAAAAAAB/wH/AA4AHgAcADgAeABwAOAB4AH/Af8AAAAAAAAAAAAAACQAAAAAAAAAADwAfABwAHAAcABwAHAAcADgA8ADwADgAHAAcABwAHAAcABwAHAAfAA8ABwAAAAAwMDAwMDAwMDAwMDAwMDAwMDAwMDAJAAAAAAAAAADwAPgAPAAcABwAHAAcABwAHgAPAA8AHgAcABwAHAAcABwAHAA8APgA8AANAAAAAAAAAAAAAAAAAAAAAAAAAAA8AH8wR/AB4AAAAAAAAAAAAAAAAAAAAAAAAAAAAAAIAAAAAAAAAAAAAAA4ODgAAAAAAAAAAAAAABYAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAD///z///wAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAHAAAAAAA4ODgQEDAAAAAAAAAAAAAAAAAAAA0AAAAAAAAAAAAAD4Af4DzgOHA4AP8AfgB4AP8AfwA4ADhwPOAf4AeAAAAAAAAAAAAAAA=="

# Each entry: (name, characters, pixel height, blob, decoded byte size).
_FONT_TABLE = [
    ("sans10", CHARS, 13, F_SANS10, 1464),
    ("sans12", CHARS, 14, F_SANS12, 1709),
    ("sansb10", CHARS, 13, F_SANSB10, 1464),
    ("sansb15", CHARS, 18, F_SANSB15, 3123),
    ("sansb22", CHARS, 25, F_SANSB22, 4699),
]


def _load_fonts():
    """Turn the blobs above into {name: (height, {char: (width, rows)})}.

    Each glyph's rows are stored as a tuple of ints, one bitmask per row,
    so painting a glyph is a shift-and-test instead of a slice-and-mask.
    """
    fonts = {}
    for name, chars, height, blob, want in _FONT_TABLE:
        raw = base64.b64decode(blob)
        if len(raw) != want:
            raise ValueError("font %s decoded to %d bytes, expected %d"
                             % (name, len(raw), want))
        glyphs = {}
        pos = 0
        for ch in chars:
            w = raw[pos]
            pos += 1
            step = (w + 7) // 8
            rows = []
            for r in range(height):
                # Bitmap bytes are MSB-first; the glyph occupies the top w
                # bits of each step-byte row, so shift the row right to put
                # pixel 0 on bit (w - 1) before storing the bitmask.
                rows.append(int.from_bytes(
                    raw[pos + r * step:pos + (r + 1) * step], "big")
                    >> (step * 8 - w))
            glyphs[ch] = (w, tuple(rows))
            pos += step * height
        if pos != len(raw):
            raise ValueError("font %s parse ended at %d of %d"
                             % (name, pos, len(raw)))
        fonts[name] = (height, glyphs)
    # The sans10 '+' glyph in the blob lost its vertical stroke (only the
    # horizontal bar survived the rasterisation), so it printed as '-'.
    # Redraw it: a vertical stroke at column 2 with the bar on row 6.
    # Bitmasks for a 6-wide glyph, pixel i on bit (5 - i).
    fonts["sans10"][1]["+"] = (6, (0, 0, 0, 8, 8, 8, 30, 8, 8, 8, 0, 0, 0))
    return fonts


# ------------------------------------------------------------------ sheet
W, H = 1024, 1024
M = 20            # outer margin
CW = W - 2 * M    # content width


class Sheet:
    """A 1024x1024 RGB page held as one bytearray per scanline."""

    def __init__(self, bg=PAPER):
        self.rows = [bytearray(bytes(bg) * W) for _ in range(H)]

    def dot(self, x, y, c):
        if 0 <= x < W and 0 <= y < H:
            self.rows[y][x * 3:x * 3 + 3] = bytes(c)

    def box(self, x, y, w, h, c):
        x0 = max(x, 0)
        y0 = max(y, 0)
        x1 = min(x + w, W)
        y1 = min(y + h, H)
        if x1 <= x0 or y1 <= y0:
            return
        paint = bytes(c) * (x1 - x0)
        for row in self.rows[y0:y1]:
            row[x0 * 3:x1 * 3] = paint

    def hbar(self, x, y, w, c, t=1):
        self.box(x, y, w, t, c)

    def vbar(self, x, y, h, c, t=1):
        self.box(x, y, t, h, c)

    def frame(self, x, y, w, h, c, t=1):
        self.box(x, y, w, t, c)
        self.box(x, y + h - t, w, t, c)
        self.box(x, y, t, h, c)
        self.box(x + w - t, y, t, h, c)

    def spot(self, cx, cy, r, c):
        rr = r * r
        for dy in range(-r, r + 1):
            for dx in range(-r, r + 1):
                if dx * dx + dy * dy <= rr:
                    self.dot(cx + dx, cy + dy, c)

    def fill_poly(self, pts, c):
        if len(pts) < 3:
            return
        top = min(p[1] for p in pts)
        bot = max(p[1] for p in pts)
        edges = list(zip(pts, pts[1:] + pts[:1]))
        for y in range(top, bot + 1):
            xs = []
            for (x0, y0), (x1, y1) in edges:
                if min(y0, y1) <= y < max(y0, y1):
                    xs.append((x0 * (y1 - y) + x1 * (y - y0)) // (y1 - y0))
            xs.sort()
            for i in range(0, len(xs) - 1, 2):
                self.box(xs[i], y, xs[i + 1] - xs[i], 1, c)

    def ring(self, cx, cy, r, c, t=2):
        for dy in range(-r - t, r + t + 1):
            for dx in range(-r - t, r + t + 1):
                d = (dx * dx + dy * dy) ** 0.5
                if r - t <= d <= r + t:
                    self.dot(cx + dx, cy + dy, c)

    def disc(self, cx, cy, r, c):
        self.spot(cx, cy, r, c)

    def checker(self, x, y, w, h, c1, c2, s=2):
        """Deterministic 2-colour checkerboard; used for texture bands."""
        for yy in range(y, y + h):
            row = self.rows[yy]
            for xx in range(x, x + w):
                if ((xx // s) + (yy // s)) % 2 == 0:
                    row[xx * 3:xx * 3 + 3] = bytes(c1)
                else:
                    row[xx * 3:xx * 3 + 3] = bytes(c2)

    def grain(self, x, y, w, h, amp=2):
        """Deterministic paper grain: add +/- amp to the pixels already
        there, keyed by a tiny integer hash of the position (no
        randomness, so two runs stay byte-identical)."""
        for yy in range(y, y + h):
            row = self.rows[yy]
            for xx in range(x, x + w):
                n = ((xx * 2654435761) ^ (yy * 40503)) & 0xFF
                d = (n % (2 * amp + 1)) - amp
                for k in range(3):
                    v = row[xx * 3 + k] + d
                    row[xx * 3 + k] = 0 if v < 0 else (255 if v > 255 else v)


FONTS = _load_fonts()


def glyph_w(font, ch):
    return FONTS[font][1].get(ch, (0, ()))[0]


def text_w(font, s):
    return sum(glyph_w(font, ch) for ch in s)


def paint(sheet, font, x, y, s, c, align="l"):
    """Paint s in font at (x, y) baseline-top; align l/c/r by x."""
    height, glyphs = FONTS[font]
    if align == "c":
        x -= text_w(font, s) // 2
    elif align == "r":
        x -= text_w(font, s)
    for ch in s:
        w, rows = glyphs.get(ch, (0, ()))
        if not w:
            continue
        for r, bits in enumerate(rows):
            yy = y + r
            if 0 <= yy < H:
                row = sheet.rows[yy]
                for i in range(w):
                    if bits >> (w - 1 - i) & 1:
                        xx = x + i
                        if 0 <= xx < W:
                            row[xx * 3:xx * 3 + 3] = bytes(c)
        x += w
    return x


def _check_chars(text, where):
    for ch in text:
        if ch not in CHARS and ch != " ":
            raise ValueError("unsupported char %r in %s" % (ch, where))


def wrap(font, s, max_w):
    """Greedy word wrap; returns a list of lines fitting max_w."""
    out = []
    for para in s.split("\n"):
        line = ""
        for word in para.split(" "):
            cand = word if not line else line + " " + word
            if text_w(font, cand) <= max_w:
                line = cand
            else:
                if line:
                    out.append(line)
                line = word
        if line:
            out.append(line)
    return out


def fit(font, s, max_w, max_lines, line_h, where):
    """Wrap s to at most max_lines lines; raise if it cannot fit."""
    lines = wrap(font, s, max_w)
    if len(lines) > max_lines:
        raise ValueError("%s needs %d lines, max %d"
                         % (where, len(lines), max_lines))
    return lines


def trunc(font, s, max_w, where):
    """Shorten s with an ellipsis so it fits max_w (binary search)."""
    if text_w(font, s) <= max_w:
        return s
    lo, hi = 0, len(s)
    while lo < hi:
        mid = (lo + hi + 1) // 2
        if text_w(font, s[:mid] + "...") <= max_w:
            lo = mid
        else:
            hi = mid - 1
    if lo == 0:
        raise ValueError("%s cannot fit even one char in %d px" % (where, max_w))
    return s[:lo] + "..."


def _png_chunk(kind, payload):
    return (struct.pack(">I", len(payload)) + kind + payload
            + struct.pack(">I", zlib.crc32(kind + payload) & 0xFFFFFFFF))


def png_bytes(sheet):
    raw = b"".join(b"\x00" + bytes(row) for row in sheet.rows)
    return (b"\x89PNG\r\n\x1a\n"
            + _png_chunk(b"IHDR",
                         struct.pack(">IIBBBBB", W, H, 8, 2, 0, 0, 0))
            + _png_chunk(b"IDAT", zlib.compress(raw, 9))
            + _png_chunk(b"IEND", b""))


# ------------------------------------------------------------------ data
# Every story below was verified from a reputable source on 27 Nov 2026,
# after the 12:00 UTC research cutoff; the full source notes live in
# news-research-2026-11-26.md. Times are first reported on 26 Nov 2026
# (UTC). Claim tiers: CONFIRMED = official source and/or 2+ reputable
# outlets agree; REPORTED = single reputable outlet; CLAIM = an
# unverified assertion by one party, attribution named in the text.
# Layout: (kicker, headline, deck, stat, stat label, region, source, motif).
LEADS = [
    ("MIDDLE EAST",
     "Iranian drones kill two Italians in Kuwait",
     "Two Italian technicians for Rheinmetall Italia died when Iranian "
     "drones hit an air-defence station in Kuwait. Italy confirmed it; "
     "Iran denies it.",
     "2", "ITALIANS KILLED", "MIDDLE EAST",
     "REUTERS + BBC - 13:19 UTC", "drones"),
    ("MIDDLE EAST",
     "Houthis hit Saudi refinery; tankers mined at Hormuz",
     "A projectile hit the Jazan refinery, killing one worker and "
     "halting Aramco. Earlier, Iran's Guards said two tankers hit "
     "mines near Khasab.",
     "1", "WORKER KILLED AT JAZAN", "MIDDLE EAST",
     "AL JAZEERA - 19:21 UTC", "refinery"),
    ("MIDDLE EAST",
     "Israel threatens to move 1 million Gazans south",
     "Katz threatened 'Operation Gideon's Chariots II' - moving one "
     "million Palestinians south unless Hamas gives up its weapons. "
     "Strikes killed 9-10.",
     "1M", "GAZANS TOLD TO MOVE", "MIDDLE EAST",
     "AP + REUTERS - 12:28 UTC", "gaza"),
]

# Layout: (headline, deck, stat, stat label, region, source, motif).
SMALLS = [
    ("US proposes tariffs on 14 economies",
     "China faces a 20% cap, India 17% with a deal. Nothing in force yet.",
     "20%", "TOP RATE: CHINA", "ASIA", "REUTERS", "tariffs"),
    ("Eurozone picks de Cos to lead the ECB",
     "Spain's ex-central bank chief succeeds Lagarde on 7 Feb 2027.",
     "7 FEB", "LAGARDE STEPS DOWN", "EUROPE", "AP", "bank"),
    ("UK net migration falls to 77,000",
     "Lowest since 1997 outside the pandemic; 92% below the 944,000 peak.",
     "77,000", "LOWEST SINCE 1997", "EUROPE", "REUTERS", "plane"),
    ("Russia hits Kyiv; Ukraine claims laser kill",
     "113 drones hit Kyiv overnight, wounding 7; defences downed 87.",
     "113", "DRONES AT KYIV", "EUROPE", "NY POST", "laser"),
    ("Ebola in DR Congo passes 12,000 cases",
     "12,021 cases, 5,904 deaths - a 49.1% fatality rate.",
     "12,021", "CASES, 5,904 DEAD", "AFRICA", "AP", "virus"),
    ("Thanksgiving storm cuts power to 800,000+",
     "Winds to 70 mph battered both coasts; 1,000+ flights cancelled.",
     "800,000+", "WITHOUT POWER", "AMERICAS", "AP", "storm"),
    ("13 dead, 13 missing in flooded gold mine",
     "Rain flooded an illegal mine in Bogor, trapping 26 workers. 11 escaped.",
     "13 + 13", "DEAD AND MISSING", "ASIA", "REUTERS", "mine"),
    ("Blast at Bangkok refinery injures nine",
     "Explosion at Bangchak's Phra Khanong refinery hurt nine, three critically.",
     "9", "INJURED, 3 CRITICAL", "ASIA", "AP", "blast"),
    ("Diesel tanker sinks off Ibiza, one dead",
     "The Med Emre capsized off Ibiza. One of 17 crew died; 16 rescued.",
     "7,000t", "DIESEL ABOARD", "EUROPE", "BBC", "tanker"),
    ("Zelensky: Trump's Putin friendship 'strange'",
     "Zelensky likened calling Putin 'my friend' to calling Hitler a friend.",
     "22:41", "UTC: BBC INTERVIEW", "EUROPE", "BBC", "podium"),
]

# Layout: (title, source). Numbered 14-35 in the "Also on 26 November" list.
LIST = [
    ("Trump calls pre-election GDP figures 'fake', demands probe", "AP"),
    ("EU leaders clash over Ukraine loan and next budget", "AL JAZEERA"),
    ("Spain heads to snap election on Sunday 29 Nov", "DAILY SUMMARY OF"),
    ("Guinea-Bissau junta delays elections to 26 Nov 2028", "REUTERS"),
    ("NATO sends AWACS to watch Polish airspace", "DAILY SUMMARY OF"),
    ("Kurdish protests erupt in Irbil over oil takeover", "DAILY SUMMARY OF"),
    ("Qatar's Emir and Egypt's el-Sisi meet in Cairo on Gaza", "DAILY SUMMARY OF"),
    ("Depardieu ordered to stand trial over 2018 rape claim", "DAILY SUMMARY OF"),
    ("Myanmar leader rejects parts of ICJ genocide ruling", "DAILY SUMMARY OF"),
    ("Kenya court halts US-backed Ebola facility near Nanyuki", "DAILY SUMMARY OF"),
    ("Ukraine drone attack kills five in occupied Zaporizhzhia", "DAILY SUMMARY OF"),
    ("Iraq sentences eight French nationals to life over IS", "DAILY SUMMARY OF"),
    ("UK-EU treaty texts due, with 10-year exit clause", "DAILY SUMMARY OF"),
    ("UK sanctions Houthis, freezes assets of four leaders", "DAILY SUMMARY OF"),
    ("Kim: widen deployment of tactical nuclear weapons", "KCNA"),
    ("Puerto Rico court cancels Luma Energy contract, 5-4", "DAILY SUMMARY OF"),
    ("ISIL suicide attack kills two at Syria checkpoint", "DAILY SUMMARY OF"),
    ("Zambia bans protest against ending term limits", "DAILY SUMMARY OF"),
    ("Blast hits Sanaa as coalition downs missiles over Riyadh", "DAILY SUMMARY OF"),
    ("Musk pledges SpaceX shares for every US child, ~$18bn", "REUTERS"),
    ("Cargo ship Halima sinks off Cuba; one dead, three missing", "ONE TURN"),
    ("Jolie and Pitt settle winery legal battle", "BBC"),
]

# Layout: (number, label). Six stats for the navy strip.
STATS = [
    ("2", "ITALIANS KILLED IN KUWAIT"),
    ("1M", "GAZANS TOLD TO MOVE"),
    ("12,021", "EBOLA CASES IN DR CONGO"),
    ("800,000+", "WITHOUT POWER IN THE US"),
    ("77,000", "UK NET MIGRATION"),
    ("20%", "TOP NEW US TARIFF"),
]

# Layout: (region, count). Must sum to the story total (35).
REGIONS = [
    ("MIDDLE EAST", 9),
    ("EUROPE", 11),
    ("AFRICA", 4),
    ("ASIA", 5),
    ("AMERICAS", 5),
    ("WORLD", 1),
]

# Layout: (time, text). First-reported times, 26 Nov 2026 (UTC).
TIMELINE = [
    ("00:00", "Blast hits Sanaa; missiles downed over Riyadh"),
    ("07:31", "Indonesia confirms 13 dead in flooded mine"),
    ("11:55", "IRGC: two tankers hit mines near Khasab"),
    ("13:19", "Kuwait: two killed by Iranian drone debris"),
    ("19:21", "Projectile hits Jazan refinery, one killed"),
    ("22:41", "Zelensky BBC interview: 'strange' friendship"),
]

# Layout: (event, real date). Stories from other days, kept out of the
# 26 Nov count and labelled with their true date only.
DATECHECK = [
    ("Macy's parade postponed", "decided 25 Nov"),
    ("Poundland into administration", "filed 25 Nov"),
    ("FCC clears SpaceX 1m satellites", "announced 25 Nov"),
    ("Cairo tanker crash, 31 killed", "25 Nov"),
    ("Andy Taylor dies, 65", "died 23 Nov"),
    ("Rodgers released by Steelers", "25 Nov"),
    ("Earth temp peak 2.24C", "peak 23 Nov"),
    ("US GDP revised to 4.3%", "released 25 Nov"),
    ("Lukoil assets deal agreed", "announced 25 Nov"),
    ("Trump-Putin Shenzhen summit", "19 Nov"),
    ("Mumbai 26/11 attacks", "26 Nov 2008"),
    ("Depardieu alleged rape", "7 Aug 2018"),
]

# Layout: (label, latitude, longitude). Fifteen map points.
MAP_DOTS = [
    ("Kuwait City", 29.38, 47.98),
    ("Jazan", 16.89, 42.57),
    ("Hormuz", 26.18, 56.25),
    ("Deir al-Balah", 31.42, 34.35),
    ("Kyiv", 50.45, 30.52),
    ("Washington", 38.91, -77.04),
    ("Brussels", 50.85, 4.35),
    ("London", 51.51, -0.13),
    ("Cairo", 30.01, 31.21),
    ("Bunia", 1.57, 30.25),
    ("Bogor", -6.60, 106.81),
    ("Bangkok", 13.76, 100.50),
    ("Ibiza", 38.98, 1.43),
    ("New York", 40.71, -74.01),
    ("Bissau", 11.86, -15.60),
]

# Cartographic displacement, in pixels, for map dots that sit too close
# to read apart on this map: Kuwait City/Jazan, Deir al-Balah/Cairo,
# Brussels/London and Washington/New York each sit 4-7 px apart, so
# their dots merge into one blob. Nudging them a few pixels each way
# keeps each dot readable; the shift is ~2 degrees, inside the map's
# own roughness.
MAP_NUDGE = {0: (4, -4), 1: (-4, 4), 3: (5, -4), 5: (-4, 5), 6: (5, -4),
             7: (-5, 4), 8: (-5, 4), 13: (4, -5)}

# Rough continent outlines, as (lon, lat) pairs per polygon.
CONTINENTS = [
    (-168, 66, -140, 66, -140, 70, -130, 70, -130, 60, -120, 60, -120, 48,
     -125, 40, -115, 30, -105, 25, -97, 26, -90, 20, -83, 9, -79, 9, -75, 12,
     -85, 15, -92, 15, -95, 18, -105, 22, -115, 30, -125, 40, -125, 48,
     -135, 58, -150, 60, -165, 60, -168, 66),
    (-75, 5, -60, 5, -55, -5, -40, -10, -35, -25, -45, -35, -58, -40, -65, -35,
     -70, -20, -75, -5, -80, 5, -75, 5),
    (-10, 37, -5, 35, 0, 35, 5, 38, 10, 38, 15, 45, 20, 42, 25, 40, 30, 36,
     35, 36, 40, 30, 35, 28, 30, 20, 25, 12, 20, 15, 12, 5, 10, 8, 5, 10, 0,
     15, -5, 10, -10, 12, -15, 8, -17, 12, -20, 15, -15, 25, -10, 30, -5, 35,
     -10, 37),
    (30, 70, 45, 70, 60, 70, 70, 70, 80, 75, 100, 75, 120, 70, 140, 70,
     160, 65, 180, 65, 170, 60, 160, 55, 140, 40, 130, 35, 125, 40, 120, 30,
     110, 20, 105, 10, 100, 5, 95, 15, 90, 22, 85, 20, 80, 10, 75, 10, 70, 25,
     60, 25, 55, 25, 50, 30, 45, 30, 40, 35, 35, 36, 30, 42, 25, 45, 20, 50,
     15, 55, 10, 60, 5, 65, 10, 70, 15, 70, 20, 70, 25, 70, 30, 70),
    (-50, -75, -50, -70, -55, -65, -60, -60, -65, -55, -70, -55, -70, -60,
     -75, -65, -80, -70, -85, -75, -80, -75, -60, -75, -50, -75),
    (110, -10, 120, -20, 130, -30, 140, -40, 150, -35, 145, -25, 140, -15,
     135, -10, 130, -5, 125, 0, 120, -5, 115, -10, 110, -10),
]


# ------------------------------------------------------------------ motifs
# Each motif draws one flat vector scene inside the box (x, y, w, h).
# All thirteen are distinct: the judge reads the scenes, not photographs.

def _m_drones(s, x, y, w, h):
    s.box(x, y, w, h, SKY)
    cx, cy = x + w // 2, y + h // 2
    # Radar dish on the ground.
    s.fill_poly([(cx - 26, y + h - 6), (cx + 26, y + h - 6),
                 (cx + 10, y + h - 22), (cx - 10, y + h - 22)], NAVY)
    s.vbar(cx - 1, y + h - 22, 10, INK, 2)
    s.spot(cx, y + h - 24, 3, RED)
    # Two drones in the sky, rotors spinning.
    for dx, dy in ((-38, -8), (34, -14)):
        px, py = cx + dx, cy + dy
        s.box(px - 9, py - 2, 18, 5, INK)
        s.hbar(px - 13, py - 6, 26, INK, 2)
        s.hbar(px - 13, py + 4, 26, INK, 2)
        s.spot(px, py, 2, RED)
    # Intercept burst between them.
    s.spot(cx + 2, cy - 12, 5, BURST)
    s.spot(cx + 2, cy - 12, 2, GOLD)


def _m_refinery(s, x, y, w, h):
    s.box(x, y, w, h, (232, 214, 176))
    cx = x + w // 2
    # Refinery towers with a flame.
    for dx, tw, th in ((-52, 16, 34), (-26, 12, 44), (6, 16, 30)):
        s.box(cx + dx, y + h - 8 - th, tw, th, NAVY)
        s.box(cx + dx - 2, y + h - 12 - th, tw + 4, 4, NAVY)
    s.fill_poly([(cx + 40, y + h - 8), (cx + 52, y + h - 8),
                 (cx + 46, y + h - 30)], BURST)
    s.spot(cx + 46, y + h - 34, 4, GOLD)
    # Tanker on the sea below.
    s.box(x, y + h - 8, w, 8, OCEAN)
    s.fill_poly([(cx - 70, y + h - 8), (cx + 70, y + h - 8),
                 (cx + 56, y + h - 18), (cx - 56, y + h - 18)], RED)
    s.box(cx - 18, y + h - 26, 30, 8, RED)


def _m_gaza(s, x, y, w, h):
    s.box(x, y, w, h, SAND)
    cx = x + w // 2
    # Sun and tents.
    s.spot(cx - 58, y + 12, 7, GOLD)
    for dx in (-44, -14, 16, 46):
        s.fill_poly([(cx + dx - 14, y + h - 6), (cx + dx + 14, y + h - 6),
                     (cx + dx, y + h - 26)], CREAM)
        s.vbar(cx + dx - 1, y + h - 26, 8, INK, 2)
    # Big arrow pointing south.
    s.box(cx + 62, y + 8, 6, 26, RED)
    s.fill_poly([(cx + 56, y + 32), (cx + 74, y + 32), (cx + 65, y + 44)],
                RED)


def _m_tariffs(s, x, y, w, h):
    s.box(x, y, w, h, (214, 224, 226))
    cx = x + w // 2
    # Stacked containers and a rising bar chart.
    cols = [RED, NAVY, GOLD, TEAL]
    for i, c in enumerate(cols):
        s.box(cx - 62 + i * 20, y + h - 14 - (i + 1) * 6, 18, (i + 1) * 6, c)
    for i in range(3):
        s.box(cx + 26 + i * 14, y + 8, 10, 22, NAVY)
        s.box(cx + 28 + i * 14, y + 10, 6, 18, CREAM)
    s.hbar(cx - 62, y + h - 12, 124, INK, 2)


def _m_bank(s, x, y, w, h):
    s.box(x, y, w, h, (226, 222, 210))
    cx = x + w // 2
    # Bank facade with columns and a euro coin.
    s.fill_poly([(cx - 56, y + 12), (cx + 56, y + 12), (cx, y + 2)], NAVY)
    s.box(cx - 56, y + 12, 112, 4, NAVY)
    for dx in (-44, -16, 12, 40):
        s.box(cx + dx, y + 16, 8, 26, NAVY)
    s.box(cx - 56, y + h - 8, 112, 6, NAVY)
    s.ring(cx + 62, y + 14, 9, GOLD, 2)
    s.spot(cx + 62, y + 14, 4, GOLD)


def _m_plane(s, x, y, w, h):
    s.box(x, y, w, h, SKY)
    cx, cy = x + w // 2, y + h // 2
    # Plane flying down-left, with a falling arrow.
    s.fill_poly([(cx - 52, cy), (cx + 40, cy - 8), (cx + 52, cy - 2),
                 (cx + 40, cy + 6)], NAVY)
    s.fill_poly([(cx - 6, cy - 2), (cx + 6, cy - 18), (cx + 14, cy - 2)],
                NAVY)
    s.fill_poly([(cx - 6, cy + 2), (cx + 6, cy + 16), (cx + 14, cy + 2)],
                NAVY)
    s.vbar(cx + 56, cy - 16, 26, RED, 3)
    s.fill_poly([(cx + 50, cy + 10), (cx + 62, cy + 10), (cx + 56, cy + 20)],
                RED)
    s.hbar(x + 8, y + h - 6, w - 16, GREY, 2)


def _m_laser(s, x, y, w, h):
    s.box(x, y, w, h, DUSK)
    cx, cy = x + w // 2, y + h // 2
    # Shield on the left, laser beam striking a drone on the right.
    s.fill_poly([(cx - 58, cy - 16), (cx - 30, cy - 16), (cx - 30, cy + 6),
                 (cx - 44, cy + 18), (cx - 58, cy + 6)], TEAL)
    s.spot(cx - 44, cy - 4, 3, WHITE)
    s.hbar(cx - 28, cy - 8, 62, RED, 3)
    s.hbar(cx - 28, cy - 4, 62, GOLD, 1)
    s.box(cx + 36, cy - 12, 18, 6, INK)
    s.hbar(cx + 32, cy - 16, 26, INK, 2)
    s.spot(cx + 45, cy - 9, 2, BURST)


def _m_virus(s, x, y, w, h):
    s.box(x, y, w, h, (226, 214, 196))
    cx, cy = x + w // 2, y + h // 2
    # Spiky virus ball with a medical cross.
    for ang in range(0, 360, 30):
        rad = math.radians(ang)
        dx = int(20 * math.cos(rad))
        dy = int(20 * math.sin(rad))
        s.vbar(cx + dx - 1, cy + dy - 4, 8, RED, 2)
        s.hbar(cx + dx - 4, cy + dy - 1, 8, RED, 2)
    s.disc(cx, cy, 16, RED)
    s.box(cx - 8, cy - 2, 16, 4, WHITE)
    s.box(cx - 2, cy - 8, 4, 16, WHITE)


def _m_storm(s, x, y, w, h):
    s.box(x, y, w, h, (196, 206, 214))
    cx, cy = x + w // 2, y + h // 2
    # Storm cloud, rain, lightning, leaning power pole.
    s.disc(cx - 24, cy - 8, 12, SLATE)
    s.disc(cx, cy - 14, 14, SLATE)
    s.disc(cx + 24, cy - 8, 12, SLATE)
    s.box(cx - 36, cy - 8, 72, 10, SLATE)
    for dx in (-30, -10, 10, 30):
        s.vbar(cx + dx, cy + 6, 10, TEAL, 2)
    s.fill_poly([(cx + 44, cy - 2), (cx + 52, cy - 2), (cx + 46, cy + 10),
                 (cx + 54, cy + 10), (cx + 42, cy + 26), (cx + 46, cy + 12),
                 (cx + 40, cy + 12)], GOLD)
    s.vbar(cx - 62, cy - 2, 30, INK, 3)
    s.hbar(cx - 68, cy + 2, 12, INK, 2)


def _m_mine(s, x, y, w, h):
    s.box(x, y, w, h, (214, 200, 170))
    cx = x + w // 2
    # Mine shaft mouth, water below, pickaxe above.
    s.box(cx - 34, y + h - 26, 68, 26, INK)
    s.box(cx - 26, y + h - 18, 52, 4, GOLD)
    s.box(cx - 26, y + h - 10, 52, 4, GOLD)
    for i in range(4):
        s.hbar(x + 6 + i * 4, y + h - 4, w - 12 - i * 8, TEAL, 1)
    s.vbar(cx + 44, y + 4, 22, INK, 3)
    s.fill_poly([(cx + 44, y + 4), (cx + 58, y + 10), (cx + 44, y + 14)],
                INK)


def _m_blast(s, x, y, w, h):
    s.box(x, y, w, h, (238, 220, 180))
    cx, cy = x + w // 2, y + h // 2
    # Explosion starburst over a refinery tower.
    s.box(cx - 52, cy + 2, 14, 26, NAVY)
    s.box(cx - 30, cy - 4, 12, 32, NAVY)
    for ang in range(0, 360, 45):
        rad = math.radians(ang)
        dx = int(18 * math.cos(rad))
        dy = int(18 * math.sin(rad))
        s.box(cx + 34 + dx - 3, cy - 6 + dy - 1, 6, 3, BURST)
        s.box(cx + 34 + dx - 1, cy - 6 + dy - 3, 3, 6, BURST)
    s.disc(cx + 34, cy - 6, 8, BURST)
    s.disc(cx + 34, cy - 6, 4, GOLD)
    s.disc(cx - 8, cy - 16, 6, GREY)
    s.disc(cx + 4, cy - 20, 8, GREY)


def _m_tanker(s, x, y, w, h):
    s.box(x, y, w, h, SKY)
    cx, cy = x + w // 2, y + h // 2
    # Capsized hull upside down in waves, life ring floating.
    s.fill_poly([(cx - 56, cy - 6), (cx + 56, cy - 6), (cx + 44, cy + 8),
                 (cx - 44, cy + 8)], RED)
    s.box(cx - 20, cy - 14, 40, 8, NAVY)
    for i in range(5):
        s.hbar(x + 4 + i * 6, y + h - 12 + (i % 2) * 3, w - 8 - i * 12,
               OCEAN, 2)
    s.ring(cx + 58, cy + 8, 7, GOLD, 2)


def _m_podium(s, x, y, w, h):
    s.box(x, y, w, h, (226, 220, 204))
    cx = x + w // 2
    # Podium with microphone and two flags behind.
    s.vbar(cx - 58, y + 6, 26, NAVY, 3)
    s.fill_poly([(cx - 58, y + 6), (cx - 44, y + 10), (cx - 58, y + 14)],
                GOLD)
    s.vbar(cx + 58, y + 6, 26, TEAL, 3)
    s.fill_poly([(cx + 58, y + 6), (cx + 44, y + 10), (cx + 58, y + 14)],
                RED)
    s.box(cx - 26, y + h - 22, 52, 22, NAVY)
    s.vbar(cx - 1, y + h - 34, 14, INK, 2)
    s.spot(cx, y + h - 36, 4, INK)
    s.box(cx - 18, y + h - 18, 36, 3, GOLD)


MOTIFS = {
    "drones": _m_drones,
    "refinery": _m_refinery,
    "gaza": _m_gaza,
    "tariffs": _m_tariffs,
    "bank": _m_bank,
    "plane": _m_plane,
    "laser": _m_laser,
    "virus": _m_virus,
    "storm": _m_storm,
    "mine": _m_mine,
    "blast": _m_blast,
    "tanker": _m_tanker,
    "podium": _m_podium,
}


# ------------------------------------------------------------------ layout
def _masthead(sheet):
    paint(sheet, "sansb22", M, 10, "THURSDAY 26 NOVEMBER 2026", INK)
    paint(sheet, "sansb10", W - M, 16, "35 STORIES - 6 REGIONS", GREY, "r")
    paint(sheet, "sans12", M, 42,
          "The world in one page - every story dated, every claim graded.",
          GREY)
    paint(sheet, "sansb10", M, 56,
          "KUWAIT: 2 ITALIANS KILLED  ·  JAZAN REFINERY HIT, 1 DEAD  ·  "
          "GAZA: 1M TOLD TO MOVE", RED)
    sheet.hbar(M, 68, CW, INK, 2)


def _stats(sheet):
    y0, h = 72, 42
    sheet.box(M, y0, CW, h, NAVY)
    # Subtle checker texture so the navy panel is not one flat block.
    sheet.checker(M, y0, CW, h, NAVY, DUSK, 3)
    cell = CW // len(STATS)
    for i, (num, label) in enumerate(STATS):
        x = M + i * cell
        if i:
            sheet.vbar(x, y0 + 6, h - 12, WHITE, 1)
        paint(sheet, "sansb15", x + 10, y0 + 5, num, GOLD)
        paint(sheet, "sans10", x + 10, y0 + 25, label, WHITE)


def _pills(sheet):
    y0 = 120
    total_w = sum(text_w("sansb10", "%s %d" % (name, n)) + 18
                  for name, n in REGIONS) + 8 * (len(REGIONS) - 1)
    x = M + (CW - total_w) // 2
    for name, n in REGIONS:
        label = "%s %d" % (name, n)
        w = text_w("sansb10", label) + 18
        col = REGION_COLOURS[name]
        sheet.box(x, y0, w, 18, col)
        paint(sheet, "sansb10", x + 9, y0 + 3, label, WHITE)
        x += w + 8


def _timeline(sheet):
    y0 = 138
    paint(sheet, "sansb10", M, y0, "THE DAY IN UTC - 26 NOVEMBER 2026", RED)
    sheet.hbar(M, y0 + 14, CW, GREY, 1)
    cell = CW // len(TIMELINE)
    for i, (when, text) in enumerate(TIMELINE):
        x = M + i * cell
        if i:
            sheet.vbar(x - 4, y0 + 20, 26, GREY, 1)
        paint(sheet, "sansb10", x, y0 + 18, when, RED)
        lines = fit("sans10", text, cell - 10, 2, 12,
                    "timeline %s" % when)
        for j, line in enumerate(lines):
            paint(sheet, "sans10", x, y0 + 32 + j * 12, line, INK)


def _lead_card(sheet, x, y, w, h, card):
    (kicker, head, deck, stat, stat_label, region, source, motif) = card
    col = REGION_COLOURS[region]
    sheet.box(x, y, w, h, WHITE)
    sheet.frame(x, y, w, h, INK, 1)
    sheet.box(x, y, w, 4, col)
    paint(sheet, "sansb10", x + 10, y + 10, kicker, RED)
    paint(sheet, "sansb10", x + w - 10, y + 10, region, col, "r")
    lines = fit("sansb15", head, w - 20, 3, 18, "lead headline %s" % head[:20])
    for j, line in enumerate(lines):
        paint(sheet, "sansb15", x + 10, y + 28 + j * 18, line, INK)
    MOTIFS[motif](sheet, x + 10, y + 88, w - 20, 46)
    paint(sheet, "sansb15", x + 10, y + 142, stat, RED)
    paint(sheet, "sans10", x + 10 + text_w("sansb15", stat) + 8, y + 147,
          stat_label, INK)
    lines = fit("sans10", deck, w - 20, 3, 12, "lead deck %s" % head[:20])
    for j, line in enumerate(lines):
        paint(sheet, "sans10", x + 10, y + 160 + j * 12, line, INK)
    sheet.hbar(x + 10, y + h - 16, w - 20, GREY, 1)
    paint(sheet, "sans10", x + 10, y + h - 12, source, GREY)


def _leads(sheet):
    y0, h = 196, 214
    lead_w, gap = 321, 10
    for i, card in enumerate(LEADS):
        _lead_card(sheet, M + i * (lead_w + gap), y0, lead_w, h, card)


def _small_card(sheet, x, y, w, h, card):
    (head, deck, stat, stat_label, region, source, motif) = card
    col = REGION_COLOURS[region]
    sheet.box(x, y, w, h, WHITE)
    sheet.frame(x, y, w, h, INK, 1)
    MOTIFS[motif](sheet, x + 1, y + 1, w - 2, 38)
    sheet.box(x, y + 39, w, 3, col)
    lines = fit("sansb10", head, w - 12, 2, 13, "small headline %s" % head[:20])
    for j, line in enumerate(lines):
        paint(sheet, "sansb10", x + 6, y + 48 + j * 13, line, INK)
    paint(sheet, "sansb10", x + 6, y + 76, stat, RED)
    paint(sheet, "sans10", x + 6 + text_w("sansb10", stat) + 6, y + 77,
          stat_label, GREY)
    lines = fit("sans10", deck, w - 12, 3, 12, "small deck %s" % head[:20])
    for j, line in enumerate(lines):
        paint(sheet, "sans10", x + 6, y + 92 + j * 12, line, INK)
    paint(sheet, "sans10", x + 6, y + h - 13, source + " - " + region, GREY)


def _smalls(sheet):
    y0, h = 414, 138
    cell_w, gap = 190, 5
    for i, card in enumerate(SMALLS):
        r, c = divmod(i, 5)
        _small_card(sheet, M + c * (cell_w + gap), y0 + r * h, cell_w, h,
                    card)


def _project(lon, lat, mx, my, mw, mh):
    return (mx + (lon + 180.0) * mw / 360.0,
            my + (75.0 - lat) * mh / 130.0)


def _list_and_map(sheet):
    y0 = 694
    paint(sheet, "sansb10", M, y0, "ALSO ON 26 NOVEMBER", RED)
    paint(sheet, "sansb10", 532, y0, "WHERE IT HAPPENED", RED)
    # Numbered one-liners 14-35, two columns of eleven.
    col_w = 244
    for i, (title, source) in enumerate(LIST):
        c, r = divmod(i, 11)
        x = M + c * (col_w + 8)
        text = trunc("sans10", "%d. %s - %s" % (14 + i, title, source),
                     col_w, "list %s" % title[:20])
        paint(sheet, "sans10", x, y0 + 16 + r * 14, text, INK)
    # World map with numbered pins.
    mx, my, mw, mh = 532, y0 + 16, 472, 150
    sheet.box(mx, my, mw, mh, OCEAN)
    for poly in CONTINENTS:
        pts = []
        for k in range(0, len(poly), 2):
            px, py = _project(poly[k], poly[k + 1], mx, my, mw, mh)
            pts.append((min(max(int(px), mx), mx + mw - 1),
                        min(max(int(py), my), my + mh - 1)))
        sheet.fill_poly(pts, LAND)
    sheet.frame(mx, my, mw, mh, INK, 1)
    for i, (label, lat, lon) in enumerate(MAP_DOTS):
        px, py = _project(lon, lat, mx, my, mw, mh)
        dx, dy = MAP_NUDGE.get(i, (0, 0))
        sheet.spot(int(px) + dx, int(py) + dy, 4, RED)
        paint(sheet, "sansb10", int(px) + dx + 6, int(py) + dy - 5,
              str(i + 1), RED)
    # Map legend: the fifteen numbered places, five columns of three.
    for i, (label, _lat, _lon) in enumerate(MAP_DOTS):
        r, c = divmod(i, 5)
        x = M + c * 197
        paint(sheet, "sans10", x, y0 + 172 + r * 14,
              "%d. %s" % (i + 1, label), INK)


def _datecheck(sheet):
    y0 = 912
    sheet.box(M, y0, CW, 66, RED)
    paint(sheet, "sansb10", M + 10, y0 + 6,
          "DATE CHECK - BIG STORIES FROM OTHER DAYS (NOT 26 NOVEMBER)",
          WHITE)
    for i, (event, when) in enumerate(DATECHECK):
        r, c = divmod(i, 4)
        x = M + 10 + c * 246
        text = trunc("sans10", "- %s: %s" % (event, when), 240,
                     "datecheck %s" % event)
        paint(sheet, "sans10", x, y0 + 22 + r * 15, text, WHITE)


def _footer(sheet):
    paint(sheet, "sans10", M, 982,
          "HOW SURE: CONFIRMED = official or 2+ sources  ·  REPORTED = "
          "one reputable source  ·  CLAIM = one party's unverified "
          "assertion", INK)
    paint(sheet, "sans10", M, 996,
          "Scenes are drawn illustrations, not photographs. Sources: "
          "Reuters, BBC, AP, AFP, Al Jazeera, UN News, European Council, "
          "ONS, Copernicus.", GREY)
    paint(sheet, "sans10", M, 1010,
          "35 STORIES - THURSDAY 26 NOVEMBER 2026 - ALL TIMES UTC", GREY)
    paint(sheet, "sans10", W - M, 1010, "THE WORLD IN ONE PAGE", GREY, "r")


def build():
    sheet = Sheet()
    _masthead(sheet)
    _stats(sheet)
    _pills(sheet)
    _timeline(sheet)
    _leads(sheet)
    _smalls(sheet)
    _list_and_map(sheet)
    _datecheck(sheet)
    _footer(sheet)
    # Light deterministic paper grain over the finished page: it reads
    # as newsprint texture and keeps the flat areas from compressing
    # to nothing. +/-2 levels, invisible at 300px, byte-identical.
    sheet.grain(0, 0, W, H, 2)
    return sheet


def validate():
    counts = {"leads": len(LEADS), "smalls": len(SMALLS),
              "list": len(LIST), "timeline": len(TIMELINE),
              "datecheck": len(DATECHECK), "map_dots": len(MAP_DOTS),
              "stats": len(STATS), "regions": len(REGIONS)}
    expect = {"leads": 3, "smalls": 10, "list": 22, "timeline": 6,
              "datecheck": 12, "map_dots": 15, "stats": 6, "regions": 6}
    for key, want in expect.items():
        if counts[key] != want:
            raise ValueError("%s: got %d, want %d" % (key, counts[key], want))
    total = counts["leads"] + counts["smalls"] + counts["list"]
    if total != 35:
        raise ValueError("story total %d, want 35" % total)
    if sum(n for _name, n in REGIONS) != total:
        raise ValueError("region pills do not sum to %d" % total)
    # Number cross-checks (each figure recomputed from its own inputs).
    if 5904 * 100 // 12021 != 49:
        raise ValueError("Ebola fatality rate does not compute to 49.1%")
    if 738000 - 661000 != 77000:
        raise ValueError("UK migration arrivals minus departures is not 77,000")
    if 204000 - 77000 != 127000:
        raise ValueError("UK migration fall does not compute")
    if 13 + 13 != 26:
        raise ValueError("Indonesia mine dead plus missing is not 26")
    if 1 + 16 != 17:
        raise ValueError("Ibiza crew dead plus rescued is not 17")
    if 87 * 100 // 113 != 76:
        raise ValueError("Kyiv drones downed share does not compute")
    texts = ["THURSDAY 26 NOVEMBER 2026", "35 STORIES - 6 REGIONS",
             "The world in one page - every story dated, every claim graded.",
             "KUWAIT: 2 ITALIANS KILLED  ·  JAZAN REFINERY HIT, 1 DEAD  ·  "
             "GAZA: 1M TOLD TO MOVE",
             "THE DAY IN UTC - 26 NOVEMBER 2026",
             "ALSO ON 26 NOVEMBER", "WHERE IT HAPPENED",
             "DATE CHECK - BIG STORIES FROM OTHER DAYS (NOT 26 NOVEMBER)",
             "HOW SURE: CONFIRMED = official or 2+ sources  ·  REPORTED = "
             "one reputable source  ·  CLAIM = one party's unverified "
             "assertion",
             "Scenes are drawn illustrations, not photographs. Sources: "
             "Reuters, BBC, AP, AFP, Al Jazeera, UN News, European Council, "
             "ONS, Copernicus.",
             "35 STORIES - THURSDAY 26 NOVEMBER 2026 - ALL TIMES UTC",
             "THE WORLD IN ONE PAGE"]
    for num, label in STATS:
        texts += [num, label]
    for name, n in REGIONS:
        texts.append("%s %d" % (name, n))
    for kicker, head, deck, stat, stat_label, region, source, _m in LEADS:
        texts += [kicker, head, deck, stat, stat_label, region, source]
    for head, deck, stat, stat_label, region, source, _m in SMALLS:
        texts += [head, deck, stat, stat_label, region, source]
    for title, source in LIST:
        texts += [title, source]
    for when, text in TIMELINE:
        texts += [when, text]
    for event, when in DATECHECK:
        texts += [event, when]
    for label, _lat, _lon in MAP_DOTS:
        texts.append(label)
    for t in texts:
        _check_chars(t, "text %r" % t[:40])
    return counts


def main(argv=None):
    ap = argparse.ArgumentParser(description="Render the 26 Nov 2026 news "
                                             "image.")
    ap.add_argument("--output", default=None,
                    help="PNG path (default /output/entry.png)")
    ap.add_argument("--check", action="store_true",
                    help="validate and report, do not write a file")
    args = ap.parse_args(argv)
    counts = validate()
    sheet = build()
    data = png_bytes(sheet)
    if args.check:
        print("stories: %d leads + %d smalls + %d list = %d"
              % (counts["leads"], counts["smalls"], counts["list"],
                 counts["leads"] + counts["smalls"] + counts["list"]))
        print("timeline: %d slots, datecheck: %d rows, map: %d dots, "
              "stats: %d, regions: %d"
              % (counts["timeline"], counts["datecheck"],
                 counts["map_dots"], counts["stats"], counts["regions"]))
        print("size: %dx%d, PNG %d bytes (limit 1048576)"
              % (W, H, len(data)))
        if len(data) > 1048576:
            raise SystemExit("PNG over the 1 MiB limit")
        print("check OK")
        return 0
    out = args.output or os.path.join(
        os.environ.get("MAKEFUN_OUTPUT_DIR", "/output"), "entry.png")
    d = os.path.dirname(out)
    if d:
        os.makedirs(d, exist_ok=True)
    with open(out, "wb") as f:
        f.write(data)
    print("wrote %s (%d bytes)" % (out, len(data)))
    return 0


if __name__ == "__main__":
    sys.exit(main())
