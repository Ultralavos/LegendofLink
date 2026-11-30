"""Legend of Link: the East Island (owner 2026-11-29; seeded games only, about 1 seed in 5).

Once Link has taken all four shrine prizes (A-D: lol_bombup's rec, bit 7 of the odds' saved bytes 11-14), three
screens change as they are laid out:
  C16  one square of the rock wall's west side opens (column 0, row 6), level with the floor in front of the entrance
  C15  a strip of land runs west from it (row 6, columns 12-15), then south down column 12
  D15  ... and on down column 12 to stairs at row 2, three squares north of the shore (the land doesn't reach it)
The stairs are a take-any cave (pick one of three; lol_heavy's caves: the destination written as Link goes in):
silver arrows, red ring, magic key; each one Link has gives way to the next of (Upgrade mix, fewer than 3 upgrades:
the next tier 3 upgrade of his line), blue book, bow, bomb upgrade that he doesn't have, else a red potion.
An old man hint tells of it in every seed that has it (one hint cave's quote, never in the random pool); seeds
without it never show the quote. Not in the manual, not on the tracker.

How: LayoutRoomOrCaveOW (bank 5) gets a return hook (lol_heavy's tileobj_reset stub, which already runs at its
start, pushes it): after the screen's squares are in PlayAreaTiles, on these screens with the four prizes, the
changed squares are written over them (bank 3, far-called), so the screen scrolls in and collides as drawn.
LOL_ISLAND=1 / 0 forces it on / off (tests)."""
import os
import random
from lol_af import Asm, BANK, place

C15, C16, D15 = 0x2E, 0x2F, 0x3E
STAIRS = (12, 2)                        # D15: column, row
PLAY = 0x6530                           # PlayAreaTiles: 22 tiles a column, column-major
PRIZES = 0x606A + 11                    # lol_odds STORE + 11: shrines A-D's saved bytes (bit 7: the prize taken)
ODDS = 5
QUOTE = "THE EAST ISLAND IS WORTH A VISIT WITH ALL FOUR SHRINE PRIZES"
OW = 0x18410
SQ_TABLE_PRIMARY, SQ_TABLE_SECONDARY = 0xA97C, 0xA9B4    # bank 5: a square's first tile / its four tiles (< $10)

# the squares (screen, column, row, square): 05 water, 0E sand / floor, 06-09 water with land above / below / left /
# right, 15 water with land above and left, 12 stairs
SAND, W_UP, W_DOWN, W_LEFT, W_RIGHT, W_UPLEFT, STAIR = 0x0E, 0x06, 0x07, 0x08, 0x09, 0x15, 0x12
X = 12
SQUARES = [(C16, 0, 6, SAND)]
SQUARES += [(C15, X - 1, r, W_RIGHT) for r in range(6, 11)]
SQUARES += [(C15, c, 5, W_DOWN) for c in range(X, 16)]
SQUARES += [(C15, c, 6, SAND) for c in range(X, 16)]
SQUARES += [(C15, X, r, SAND) for r in range(7, 11)]
SQUARES += [(C15, X + 1, 7, W_UPLEFT)] + [(C15, c, 7, W_UP) for c in range(X + 2, 16)]
SQUARES += [(C15, X + 1, r, W_LEFT) for r in range(8, 11)]
SQUARES += [(D15, X - 1, r, W_RIGHT) for r in range(0, 3)]
SQUARES += [(D15, X, 0, SAND), (D15, X, 1, SAND), (D15, X, 2, STAIR), (D15, X, 3, W_UP)]
SQUARES += [(D15, X + 1, r, W_LEFT) for r in range(0, 3)]


def _seed():
    return os.environ.get("LOL_SEED") or os.environ.get("LOL_SET_SEED") or "0"


def _active():
    import lol_fixed
    if not lol_fixed.FIXED:
        return False
    forced = os.environ.get("LOL_ISLAND")
    if forced in ("0", "1"):
        return forced == "1"
    return random.Random(f"lol east island {_seed()}").randrange(ODDS) == 0


ACTIVE = _active()


def describe():
    return "East Island: " + ("yes (stairs D15, after the four shrine prizes)" if ACTIVE else "none this seed")


def quote_index():
    """The island quote's index among the hint quotes (lol_genload.hint_quotes appends it after the seed's lines)."""
    import lol_genload as GL
    return len(GL.hint_lines())


def hint_cave(caves):
    """Which of the hint caves (their STORE indexes) tells of the island."""
    return random.Random(f"lol east island hint {_seed()}").choice(caves)


def _quads(rom):
    b5 = BANK(5) - 0x8000
    out = {}
    for sq in {s for _, _, _, s in SQUARES}:
        if sq < 0x10:
            o = b5 + SQ_TABLE_SECONDARY + 4 * sq
            out[sq] = tuple(rom[o:o + 4])
        else:
            t = rom[b5 + SQ_TABLE_PRIMARY + sq]
            out[sq] = (t, t + 1, t + 2, t + 3)
    return out


def check(rom):
    """The screens are as the design expects (water where the land goes, rock at C16's gap, no cave at D15)."""
    import sys
    import lolpaths
    if lolpaths.ZORA not in sys.path:
        sys.path.insert(0, lolpaths.ZORA)
    from zora.rom.vanilla_overworld import layouts as L
    from zora.rom.vanilla_overworld.tables import ROOM_LAYOUTS_OW
    ta = bytes(rom).index(ROOM_LAYOUTS_OW.read(rom))
    heaps = L._heap_starts(rom)
    for s, c, r, new in SQUARES:
        code = rom[OW + 0x180 + s] & 0x7F
        col = L._column(rom, heaps[rom[ta + code * 16 + c] >> 4], rom[ta + code * 16 + c] & 15)
        want = 0x1B if s == C16 else (0x07 if (s, c, r) == (D15, X, 4) else 0x05)
        assert col[r] == want, (hex(s), c, r, hex(col[r]))
    assert rom[OW + 0x80 + D15] >> 2 == 0, "D15 has a cave"


_CODE = {}


def code(rom):
    """Bank 3 (far-called from the hook): the changed squares, on these screens once the four prizes are taken."""
    if "isl" in _CODE:
        return _CODE["isl"]
    q = _quads(rom)
    kinds = sorted(q)

    def build(org):
        a = Asm(org)
        a.label("isl").b(0xA5, 0x10).br(0xD0, "i_r")
        a.abs(0xAD, PRIZES).abs(0x2D, PRIZES + 1).abs(0x2D, PRIZES + 2).abs(0x2D, PRIZES + 3).br(0x10, "i_r")
        a.b(0xA5, 0x0C, 0x48, 0xA5, 0x0D, 0x48, 0xA2, len(SQUARES) - 1)
        a.label("i_l").abs(0xBD, "rm").b(0xC5, 0xEB).br(0xD0, "i_n")
        a.abs(0xBD, "lo").b(0x85, 0x0C).abs(0xBD, "hi").b(0x85, 0x0D)
        a.b(0x8A, 0x48).abs(0xBD, "qi").b(0xAA)
        for k, off in enumerate((0, 1, 22, 23)):
            a.b(0xA0, off).abs(0xBD, f"q{k}").b(0x91, 0x0C)
        a.b(0x68, 0xAA)
        a.label("i_n").b(0xCA).br(0x10, "i_l")
        a.b(0x68, 0x85, 0x0D, 0x68, 0x85, 0x0C)
        a.label("i_r").b(0x60)
        offs = [PLAY + c * 44 + r * 2 for _, c, r, _ in SQUARES]
        a.label("rm").b(*[s for s, _, _, _ in SQUARES])
        a.label("lo").b(*[o & 0xFF for o in offs])
        a.label("hi").b(*[o >> 8 for o in offs])
        a.label("qi").b(*[kinds.index(s) for _, _, _, s in SQUARES])
        for k in range(4):
            a.label(f"q{k}").b(*[q[s][k] for s in kinds])
        return a
    from lol_newups import put3
    a = put3(rom, 3, build)
    _CODE["isl"] = a.labels["isl"]
    return _CODE["isl"]


def apply_rom(rom: bytearray, notes: list) -> None:
    """D15's cave exit at the stairs (where Link comes back out): column in table A, row in table F."""
    if not ACTIVE:
        notes.append(describe())
        return
    check(rom)
    c, r = STAIRS
    rom[OW + D15] = (c << 4) | (rom[OW + D15] & 0x0F)
    # (the exit row puts Link one square below it: below the stairs is the lake, so he comes out on the stairs)
    rom[OW + 0x280 + D15] = (rom[OW + 0x280 + D15] & 0xF8) | (r - 1)
    notes.append(describe())
