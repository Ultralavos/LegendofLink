"""Legend of Link: Shrine-heart (owner 2026-11-29; seeded Random shapes games only, 1 in 100). Not in the manual, not
on the tracker.

  the wall   D7's rock at (5, 3), above the sand: a bomb's blast there opens a cave mouth (the secret tune; found stays
             found: the screen's world flags bit 7). Once Link has 8 heart containers a heart container blinks on it.
  the shrine destination $0E (A-F's E: the second quest's level 4, lol_af): an L on grid 4, column 1 and row A
             (A1-H1, A1-A8: 15 rooms), laid on the grid before its other shapes (lol_sets). Its label SHRINE-heart (the
             status bar's heart tile for the letter). In at H1 (the entrance; south leaves); every room but H1 and A8
             holds a mugger: GOTTA HAVE HEART, the heart container his only offer (at 3 containers he takes the
             health and leaves the containers, as the game's mugger does); the way on is a shutter until paid, the way
             back open. A8: an old man, CJ WOULD BE IMPRESSED!, and the Heart Ring.
  the ring   the red ring item ($13) with the rings' sprite pair ($46) showing the Heart Ring (the owner's mock: the
             red ring's band with a heart): written in the shrine (its load) and, once Link has it, at every overworld
             load (lol_pictures' LOAD; else the ROM's own ring). Taken (the frame hook, in the shrine: A8's item bit
             just set): 16 heart containers, all full; the ring byte 2 (the red ring's protection); Link pink ($25,
             his saved color, the palette sent 16 frames over); regeneration as the upgrade's (no upgrade bit: no
             icon). Owned = A8's room item bit (grid 4's room memory, $06FF + 7) and the ring byte 2.
  the hint   one hint cave says GOTTA HAVE HEART (lol_entrances.fixed_quotes; never in the random pool).

How: the shrine has no record (lol_genload's find fails for slot $0E): the level load hook's no-record exit runs LOAD
(a data bank, far-called): its 15 rooms (A-F bytes), the level info's first $7C bytes (palette, counts, start room,
flags $06FF, the heart, no cellars, the map). The mugger ($51, bank 1): his words (the hint buffer, quote selector 6),
one ware and its price ("-1"), while in the shrine (A-F inside, level 4). The old man: InitUnderworldPerson's level 4
entry, chained (a take-any, one ware; his words set after InitCave's). The wall: lol_heavy's caves (the destination
as Link goes in), the layout hook (the cave mouth and the way in, also as Link leaves the shrine) and the frame hook.
LOL_HSHRINE=1 / 0 forces it (tests)."""
import os
import random
from lol_af import Asm, BANK, place, patch

D7 = 0x36
WALL_AT = (5, 3)
CAVE_SQ, WALL_SQ = 0x0C, 0x1B
OW = 0x18410
PLAY = 0x6530
ATTR_B = 0x68FE
OW_FLAGS = 0x067F                        # the overworld's room flags (screen A1 first)
SQ_TABLE_SECONDARY = 0xA9B4
OAM = 0x02FC                             # (the last two sprites, as lol_island's marks)
HEART_SPR = 0x68                         # the heart container's sprite pair (its left half; the right one flipped)
RED_RING = 0x13                          # the Heart Ring is the red ring item, its picture swapped (RING_TILE)
ITEM = RED_RING                          # (A8's ware)
RING_TILE = 0x46                         # the rings' sprite pair ($0000 table): $0460-$047F
RING, HEARTS, PARTIAL = 0x0662, 0x066F, 0x0670
INSIDE = 0x0678                          # lol_af: 1 inside A-F
LEVEL = 4                                # destination $0E: the second quest's level 4
FLAGS = 0x06FF                           # grid 4's room memory (the game's own, saved)
A8, H1 = 0x07, 0x70
A8_FLAG = FLAGS + A8
TAKEN = 0x10                             # a room's item bit
PINK = 0x25
PEND = 0x01BF                            # (stack page, unused): the pink palette still to send
HEART_TILE = 0xF2                        # the status bar's full heart
QUOTE = "GOTTA HAVE HEART"
OLD_MAN = "CJ WOULD BE IMPRESSED!"
# the L: column 1 (H1 up to A1), then row A (A2 on to A8)
PATH = [r * 16 for r in range(7, -1, -1)] + list(range(1, 8))
CELLS = sorted(PATH)
N_, E_, S_, W_ = 0, 1, 2, 3
OPEN, WALL, SHUT = 0, 1, 7
MUGGER_C, PERSON_D, ELDER_C, NOTHING = 0x11, 0xA6, 0x0C, 0x03
MONEY_OR_LIFE = 6
ENTRANCE = 0x21
# the shrine's colors: the first quest's palette rows with pinks for the walls
PALETTE = bytes.fromhex("3f0020"
                        "0f300012" "0f162736" "0f051525" "0f161525"
                        "0f292717" "0f022230" "0f162730" "0f051525") + b"\xff"


def _seed():
    return os.environ.get("LOL_SEED") or os.environ.get("LOL_SET_SEED") or "0"


def _active():
    import lol_fixed
    if not lol_fixed.FIXED:
        return False
    f = os.environ.get("LOL_HSHRINE")
    if f in ("0", "1"):
        return f == "1"
    if os.environ.get("LOL_SET", "lol") != "shapes":
        return False
    return random.Random(f"lol heart shrine {_seed()}").random() < 0.01


ACTIVE = _active()


def describe():
    return "Shrine-heart: D7's wall (5, 3), the L on grid 4" if ACTIVE else "Shrine-heart: not this seed"


def quote_index():
    """Its quote's index among the hint quotes (lol_genload.hint_quotes: after the seed's lines and the island's)."""
    import lol_genload as GL
    import lol_island
    return len(GL.hint_lines()) + (1 if lol_island.ACTIVE else 0)


def hint_cave(caves, taken=()):
    left = [c for c in caves if c not in taken] or list(caves)
    return random.Random(f"lol heart shrine hint {_seed()}").choice(left)


def encode(text):
    """A quote in the old man's box (3 lines of 22, centred)."""
    import textwrap
    import sys
    import lolpaths
    if lolpaths.ZORA not in sys.path:
        sys.path.insert(0, lolpaths.ZORA)
    from zora.rom.serialize.text import _encode_quote
    w = textwrap.wrap(text, 22)
    assert len(w) <= 3, text
    w = [" " * ((22 - len(x)) // 2) + x for x in w]
    b = bytes(_encode_quote("|".join(w), center=False))
    assert len(b) <= 80
    return b


# ---------------------------------------------------------------- the shrine's rooms and level info

def rooms():
    """15 rooms: (cell, A, B, C, D, E, F)."""
    step = {N_: -16, S_: 16, E_: 1, W_: -1}
    out = []
    for i, c in enumerate(PATH):
        w = [WALL] * 4
        for j, kind in ((i - 1, OPEN), (i + 1, SHUT)):
            if 0 <= j < len(PATH):
                d = next(s for s, v in step.items() if c + v == PATH[j])
                w[d] = kind
        if c == H1:
            w[S_] = OPEN                         # (the way out)
            w[N_] = OPEN
            cc, d, f = 0x00, ENTRANCE, 0x00
        elif c == A8:
            cc, d, f = ELDER_C, PERSON_D, 0x00
        else:
            cc, d, f = MUGGER_C, PERSON_D, MONEY_OR_LIFE
        a = (w[N_] << 5) | (w[S_] << 2) | 2
        b = (w[W_] << 5) | (w[E_] << 2) | 2
        out.append(bytes([c, a, b, cc, d, NOTHING, f]))
    return out


def info():
    """The level info's first $7C bytes."""
    import sys
    import lolpaths
    if lolpaths.ZORA not in sys.path:
        sys.path.insert(0, lolpaths.ZORA)
    from zora.generate.shapes.minimap import synthesize_minimap
    md, cmds, start, cur = synthesize_minimap(set(CELLS))
    b = bytearray([0xFF] * 0x7C)
    b[0:len(PALETTE)] = PALETTE
    b[0x24:0x29] = bytes([0x03, 0x05, 0x06, 0x08, 0xDD])            # (the first quest's counts)
    b[0x29:0x2D] = bytes([0x89, 0x89, 0x89, 0x89])                  # (item spots: the middle)
    b[0x2D], b[0x2E] = start, cur
    b[0x2F], b[0x30] = H1, 0x7F                                     # (no prize room: H16, next to nothing here)
    b[0x31], b[0x32] = FLAGS & 0xFF, FLAGS >> 8
    b[0x33] = HEART_TILE
    b[0x34:0x3E] = b"\xff" * 10                                     # no cellars
    b[0x3E] = 0x7F
    m = bytes(md) + bytes(cmds) + b"\xff" * (45 - len(cmds))
    assert len(m) == 61
    b[0x3F:0x3F + 61] = m
    return bytes(b)


def put_load(rom):
    """LOAD in a data bank; returns (bank, cpu)."""
    from lol_genload import ATTR, INFO
    from lol_newups import best_in
    data = b"".join(rooms())
    inf = info()

    def build(org):
        a = Asm(org)
        a.label("load").b(0xA2, 0x00)
        a.label("l_r").abs(0xBD, "rooms").b(0xA8)                    # Y = the cell
        for t in range(6):
            a.abs(0xBD, "rooms1" if t == 0 else f"rooms{t + 1}").abs(0x99, ATTR[t])
        a.b(0x8A, 0x18, 0x69, 0x07, 0xAA, 0xE0, len(data)).br(0xD0, "l_r")
        a.b(0xA0, 0x00)
        a.label("l_i").abs(0xB9, "inf").abs(0x99, INFO).b(0xC8, 0xC0, 0x7C).br(0xD0, "l_i")
        a.b(0x60)
        a.label("rooms").b(*data)
        a.label("inf").b(*inf)
        for t in range(6):
            a.labels[f"rooms{t + 1}"] = a.labels["rooms"] + 1 + t
        return a
    n = len(build(0x8000).bytes())
    for bank in (13, 9, 10, 11, 12):
        try:
            at = best_in(rom, bank, n, 0x8000, 0xBB00)
        except AssertionError:
            continue
        if at is None:
            continue
        place(rom, bank, at, build(at).bytes())
        return bank, at
    raise AssertionError("no room for Shrine-heart's load")


# ---------------------------------------------------------------- the overworld: D7's wall

_OW = {}


def _quad(rom, sq):
    b5 = BANK(5) - 0x8000
    o = b5 + SQ_TABLE_SECONDARY + 4 * sq
    return tuple(rom[o:o + 4])


def ow_code(rom):
    """Bank 3: "lay" (the layout hook: the cave mouth once found), "fr" (the frame hook on D7: the mark, the blast)."""
    if "fr" in _OW:
        return _OW
    q = _quad(rom, CAVE_SQ)
    c, r = WALL_AT
    sx, sy = c * 16, 0x40 + r * 16
    off = PLAY + c * 44 + r * 2
    pp = 0x2100 + r * 64 + 2 * c

    def build(org):
        a = Asm(org)
        # lay: D7 found (not a cave's inside): the cave mouth into PlayAreaTiles
        # (leaving the shrine the game lays out D7 too: its mode then is the level's way out, not a cave's inside)
        a.label("lay").b(0xA5, 0x10).br(0xD0, "l_r").b(0xA5, 0xEB, 0xC9, D7).br(0xD0, "l_r")
        a.b(0xA5, 0x12, 0xC9, 0x0B).br(0xF0, "l_r")
        a.abs(0x20, "flag").b(0x29, 0x80).br(0xF0, "l_r")
        a.abs(0xAD, ATTR_B + D7).b(0x29, 0x03, 0x09, 0x0E << 2).abs(0x8D, ATTR_B + D7)   # (the way in: lol_heavy's
        a.label("wpl")                                                                  #  entry sets it too)
        for k, o in enumerate((0, 1, 22, 23)):
            a.b(0xA9, q[k]).abs(0x8D, off + o)
        a.label("l_r").b(0x60)
        # flag: A = D7's world flags (the overworld's own: leaving the shrine, the level's pointer is still in)
        a.label("flag").abs(0xAD, OW_FLAGS + D7).b(0x60)
        # fr (play only, not found): the mark at 8 containers (blinking), a bomb's blast within 16 px: the reveal
        a.label("fr").b(0xA5, 0x12, 0xC9, 0x05).br(0xD0, "f_x")
        a.abs(0x20, "flag").b(0x29, 0x80).br(0xD0, "f_x")
        a.abs(0xAD, HEARTS).b(0xC9, 0x70).br(0x90, "f_nm")                   # (containers - 1 in the high nibble)
        a.b(0xA5, 0x15, 0x29, 0x08).br(0xF0, "f_nm")
        a.b(0xA9, (sy - 1) & 0xFF).abs(0x8D, OAM).abs(0x8D, OAM - 4).b(0xA9, HEART_SPR).abs(0x8D, OAM + 1)
        a.abs(0x8D, OAM - 3).b(0xA9, 0x02).abs(0x8D, OAM - 2).b(0xA9, 0x42).abs(0x8D, OAM + 2)   # (two halves,
        a.b(0xA9, sx).abs(0x8D, OAM - 1).b(0xA9, sx + 8).abs(0x8D, OAM + 3)                      #  the right flipped)
        a.label("f_nm").b(0xA2, 0x11)
        a.label("w_l").b(0xB5, 0xAC, 0xC9, 0x13).br(0xD0, "w_n")
        a.b(0xB5, 0x70, 0x38, 0xE9, sx).abs(0x20, "abs").b(0xC9, 0x10).br(0xB0, "w_n")
        a.b(0xB5, 0x84, 0x38, 0xE9, sy).abs(0x20, "abs").b(0xC9, 0x14).br(0xB0, "w_n")
        a.abs(0x20, "reveal").abs(0x4C, "f_out")
        a.label("w_n").b(0xCA, 0xE0, 0x10).br(0xB0, "w_l")
        a.label("f_out")
        a.label("f_x").b(0x60)
        # reveal: the flag, the tune, the square into PlayAreaTiles and onto the screen
        a.label("reveal").abs(0xAD, OW_FLAGS + D7).b(0x09, 0x80).abs(0x8D, OW_FLAGS + D7).b(0xA9, 0x04).abs(0x8D, 0x0602)
        a.abs(0x20, "wpl")
        a.abs(0xAC, 0x0301)
        a.b(0xA9, pp >> 8).abs(0x99, 0x0302).abs(0x99, 0x0307)
        a.b(0xA9, pp & 0xFF).abs(0x99, 0x0303).b(0xA9, (pp + 0x20) & 0xFF).abs(0x99, 0x0308)
        a.b(0xA9, 0x02).abs(0x99, 0x0304).abs(0x99, 0x0309)
        a.b(0xA9, q[0]).abs(0x99, 0x0305).b(0xA9, q[2]).abs(0x99, 0x0306)
        a.b(0xA9, q[1]).abs(0x99, 0x030A).b(0xA9, q[3]).abs(0x99, 0x030B)
        a.b(0xA9, 0xFF).abs(0x99, 0x030C).b(0x98, 0x18, 0x69, 0x0A).abs(0x8D, 0x0301).b(0x60)
        a.label("abs").br(0xB0, "a_r").b(0x49, 0xFF, 0x69, 0x01)
        a.label("a_r").b(0x60)
        # tk (the frame hook, in the shrine): A8's ware just taken (the red ring's take done): the Heart Ring's
        # 16 full containers, the ring, pink (his saved color and the palette)
        a.label("tk").abs(0xAD, A8_FLAG).b(0x29, TAKEN).br(0xF0, "tk_r")
        a.b(0xA6, 0x16).abs(0xBC, 0xEA0E).abs(0xB9, 0x6804).b(0xC9, PINK).br(0xF0, "tk_p")
        a.b(0xA9, PINK).abs(0x99, 0x6804).abs(0x8D, 0x6B92).b(0xA9, 0x10).abs(0x8D, PEND)
        a.b(0xA9, 0xFF).abs(0x8D, HEARTS).abs(0x8D, PARTIAL).b(0xA9, 0x02).abs(0x8D, RING)
        # the palette sent while nothing else is (the take's own transfers go first)
        a.label("tk_p").abs(0xAD, PEND).br(0xF0, "tk_r").b(0xA5, 0x14).br(0xD0, "tk_r")
        a.abs(0xAC, 0x0301).b(0xA2, 0x00)                     # ($3F11, Link's color, in the tile buffer)
        a.label("tk_l").abs(0xBD, "tk_b").abs(0x99, 0x0302).b(0xC8, 0xE8, 0xE0, 0x05).br(0xD0, "tk_l")
        a.b(0x88).abs(0x8C, 0x0301).abs(0xCE, PEND).b(0x60)   # (sent 16 frames over: a frame's other transfer
                                                              #  may take the buffer's place)
        a.label("tk_b").b(0x3F, 0x11, 0x01, PINK, 0xFF)
        a.label("tk_r").b(0x60)
        return a
    from lol_newups import put3
    a = put3(rom, 3, build)
    _OW.update(a.labels)
    return _OW


_RW = {}


def rw_code(rom):
    """Bank 0 "rw": the rings' sprite pair written now (the picture off; the next NMI turns it on): the Heart Ring's
    in the shrine or once Link has it, else the ROM's own. Called from lol_pictures' LOAD (every overworld load) and
    the shrine's load."""
    if "rw" in _RW:
        return _RW["rw"]
    import lol_bombup as B
    from lol_newups import free_in
    rows = picture()
    heart = B.tile_bytes(rows[:8]) + B.tile_bytes(rows[8:])
    o = B.SPR_CHR + RING_TILE * 16
    orig = bytes(rom[o:o + 32])

    def build(org):
        a = Asm(org)
        a.label("rw").b(0xA9, 0x00).abs(0x8D, 0x2001).b(0xA5, 0xFF, 0x29, 0x7B).abs(0x8D, 0x2000)
        a.abs(0xAD, 0x2002).b(0xA9, (RING_TILE * 16) >> 8).abs(0x8D, 0x2006)
        a.b(0xA9, (RING_TILE * 16) & 0xFF).abs(0x8D, 0x2006)
        a.abs(0xAD, INSIDE).br(0xF0, "rw_o").b(0xA5, 0x10, 0xC9, LEVEL).br(0xF0, "rw_h")
        a.label("rw_o")
        owned(a, "rw_n")
        a.label("rw_h").b(0xA2, 0x00).label("rw_hl").abs(0xBD, "heart").abs(0x8D, 0x2007).b(0xE8, 0xE0, 0x20)
        a.br(0xD0, "rw_hl").br(0xF0, "rw_x")
        a.label("rw_n").b(0xA2, 0x00).label("rw_nl").abs(0xBD, "orig").abs(0x8D, 0x2007).b(0xE8, 0xE0, 0x20)
        a.br(0xD0, "rw_nl")
        a.label("rw_x").abs(0xAD, 0x2002).b(0xA5, 0xFF).abs(0x8D, 0x2000).b(0x60)
        a.label("heart").b(*heart)
        a.label("orig").b(*orig)
        return a
    from lol_newups import best_in             # (bank 0's free run past lol_upgrades' common code, $BE1E-$BEBC:
    n = len(build(0x8000).bytes())            #  written by no other bank's copies)
    at = best_in(rom, 0, n, 0xBE10, 0xBEBD)
    assert at is not None, "no room in bank 0 for the Heart Ring's picture"
    place(rom, 0, at, build(at).bytes())
    _RW["rw"] = at
    return at


def check(rom):
    import sys
    import lolpaths
    if lolpaths.ZORA not in sys.path:
        sys.path.insert(0, lolpaths.ZORA)
    from zora.rom.vanilla_overworld import layouts as L
    from zora.rom.vanilla_overworld.tables import ROOM_LAYOUTS_OW
    ta = bytes(rom).index(ROOM_LAYOUTS_OW.read(rom))
    heaps = L._heap_starts(rom)
    code = rom[OW + 0x180 + D7] & 0x7F
    c, r = WALL_AT
    col = L._column(rom, heaps[rom[ta + code * 16 + c] >> 4], rom[ta + code * 16 + c] & 15)
    assert col[r] == WALL_SQ, hex(col[r])
    assert rom[OW + 0x80 + D7] >> 2 == 0, "D7 has a cave"


# ---------------------------------------------------------------- the persons (bank 1)

def persons(rom, notes):
    """The mugger's words, ware and price in the shrine; A8's old man (the level 4 entry of InitUnderworldPerson).
    Bank 1's free runs are small: three pieces there, the words in bank 0 (far-called copies)."""
    import lol_v3core as V
    from lol_newups import free_in
    from lol_saveblock import HINT_BUF
    from lol_modes import HINT_SEL
    from lol_choice import TABLE, INIT_CAVE, WARES, PRICES, SAVE_X
    words = encode(QUOTE)
    oldw = encode(OLD_MAN)
    prev = rom[TABLE + 2 * LEVEL] | rom[TABLE + 2 * LEVEL + 1] << 8

    def b0(o):                          # bank 0: the words into the hint buffer
        a = Asm(o)
        a.label("cw").b(0xA0, len(words) - 1)
        a.label("cw_l").abs(0xB9, "words").abs(0x99, HINT_BUF).b(0x88).br(0x10, "cw_l").b(0x60)
        a.label("co").b(0xA0, len(oldw) - 1)
        a.label("co_l").abs(0xB9, "oldw").abs(0x99, HINT_BUF).b(0x88).br(0x10, "co_l").b(0x60)
        a.label("words").b(*words)
        a.label("oldw").b(*oldw)
        return a
    W = V.put0(rom, b0).labels
    spots = []

    def put1(build):
        n = len(build(0x8000).bytes())
        for lo, hi in ((0xBD00, 0xBF00), (0xB800, 0xBF00), (0x8C00, 0x8D00)):
            try:
                at = free_in(rom, 1, n, lo, hi)
            except AssertionError:
                continue
            a = build(at)
            place(rom, 1, at, a.bytes())
            spots.append(f"${at:04X}")
            return a.labels
        raise AssertionError(f"no {n} bytes in bank 1 for Shrine-heart's persons")

    def bB(o):
        a = Asm(o)
        # the old man (A8): the Heart Ring (take-any, one ware), his words
        a.label("om").abs(0xAD, INSIDE).br(0xF0, "om_v").b(0xA5, 0x10, 0xC9, LEVEL).br(0xD0, "om_v")
        a.b(0xA5, 0xEB, 0xC9, A8).br(0xF0, "om_go")
        a.label("om_v").abs(0x4C, prev)
        a.label("om_go").abs(0x8E, SAVE_X).b(*V.far(0, W["co"]))
        a.b(0xA9, 0x6B).abs(0x8D, 0x0350)
        a.b(0xA2, 0x02).label("om_s").abs(0xBD, WARES).b(0x48).abs(0xBD, PRICES).b(0x48)
        a.b(0xA9, 0x00).abs(0x9D, PRICES).b(0xCA).br(0x10, "om_s")
        a.b(0xA9, 0x3F).abs(0x8D, WARES).b(0xA9, ITEM).abs(0x8D, WARES + 1).b(0xA9, 0x7F).abs(0x8D, WARES + 2)
        a.abs(0xAE, SAVE_X).abs(0x20, INIT_CAVE)
        a.b(0xA9, HINT_SEL).abs(0x8D, 0x0415)                 # (his words: after InitCave's own; lol_modes' cave
                                                              #  routine clears QOVR on the way)
        a.b(0xA2, 0x00).label("om_r").b(0x68).abs(0x9D, PRICES).b(0x68).abs(0x9D, WARES).b(0xE8, 0xE0, 0x03)
        a.br(0xD0, "om_r").abs(0xAE, SAVE_X).b(0x60)
        return a
    LB = put1(bB)

    def bA(o):
        a = Asm(o)
        # hin: Z set in the shrine (A-F, level 4)
        a.label("hin").abs(0xAD, INSIDE).br(0xF0, "h_n").b(0xA5, 0x10, 0xC9, LEVEL, 0x60)
        a.label("h_n").b(0xA9, 0x01, 0x60)
        # the mugger's words (bank 1 $8A47: LDA #$36 / STA $0415)
        a.label("mt").abs(0x20, "hin").br(0xD0, "mt_v").b(*V.far(0, W["cw"])).b(0xA9, HINT_SEL).br(0xD0, "mt_s")
        a.label("mt_v").b(0xA9, 0x36)
        a.label("mt_s").abs(0x8D, 0x0415).b(0x60)
        # the wares drawn (bank 1 $8BB5: JSR $8BCB): only the heart container
        a.label("md").abs(0x20, "hin").br(0xD0, "md_v").b(0xA2, 0x00).abs(0x4C, 0x8BCD)
        a.label("md_v").abs(0x4C, 0x8BCB)
        # the pick (state 2, $8BEF): only the heart container
        a.label("mp").abs(0x20, "hin").br(0xD0, "mp_v").b(0xA2, 0x00).abs(0x4C, 0x8BF1)
        a.label("mp_v").abs(0x4C, 0x8BEF)
        return a
    LA = put1(bA)
    hin = LA["hin"]

    def bC(o):
        a = Asm(o)
        # the price (bank 1 $8BEA: LDA #$76 / JMP $87F2): "-1" under the heart container only
        a.label("mc").abs(0x20, hin).br(0xD0, "mc_v")
        a.abs(0xAC, 0x0301).b(0xA2, 0x00)
        a.label("mc_l").abs(0xBD, "cost").abs(0x99, 0x0302).b(0xC8, 0xE8, 0xE0, 0x06).br(0xD0, "mc_l")
        a.b(0x88).abs(0x8C, 0x0301).b(0xA9, 0x00).abs(0x4C, 0x87F2)
        a.label("mc_v").b(0xA9, 0x76).abs(0x4C, 0x87F2)
        a.label("cost").b(0x22, 0xCB, 0x02, 0x62, 0x01, 0xFF)
        return a
    LC = put1(bC)

    j = lambda L, n_: bytes([0x20, L[n_] & 0xFF, L[n_] >> 8])
    patch(rom, 1, 0x8A47, bytes([0xA9, 0x36, 0x8D, 0x15, 0x04]), j(LA, "mt"))
    patch(rom, 1, 0x8BB5, bytes([0x20, 0xCB, 0x8B]), j(LA, "md"))
    o = BANK(1) + 0x8BC1 - 0x8000
    assert rom[o:o + 2] == bytes([0xEF, 0x8B])
    rom[o:o + 2] = bytes([LA["mp"] & 0xFF, LA["mp"] >> 8])
    patch(rom, 1, 0x8BEA, bytes([0xA9, 0x76, 0x4C, 0xF2, 0x87]), bytes([0x4C, LC["mc"] & 0xFF, LC["mc"] >> 8]))
    rom[TABLE + 2 * LEVEL:TABLE + 2 * LEVEL + 2] = bytes([LB["om"] & 0xFF, LB["om"] >> 8])
    notes.append(f"Shrine-heart persons: bank 1 {', '.join(spots)}, words bank 0 ${W['cw']:04X}")


# ---------------------------------------------------------------- pieces other modules emit (only when ACTIVE)

def owned(a, no):
    """Branch to no unless Link has the Heart Ring (A used)."""
    a.abs(0xAD, A8_FLAG).b(0x29, TAKEN).br(0xF0, no)
    a.abs(0xAD, RING).b(0xC9, 0x02).br(0xD0, no)


MOCK = ["................", "................", "................", "......11.11.....", ".....1211111....",
        ".....1111111....", "......11111.....", ".......111......", ".....23.1..1....", ".....3.....3....",
        ".....33...3.....", "......3333......", "................", "................", "................",
        "................"]


def picture():
    """The ring's 8x16 picture (the owner's mock, columns 4-11): 1 red, 2 orange (the band), 3 white."""
    m = {".": ".", "1": "1", "2": "3", "3": "2"}
    return ["".join(m[ch] for ch in row[4:12]) for row in MOCK]


def apply(rom, notes):
    """Late (before lol_genload.finish): the load, the persons, D7's exit and the frame hook's call."""
    if not ACTIVE:
        notes.append(describe())
        return
    import lol_v3core as V
    check(rom)
    c, r = WALL_AT
    rom[OW + D7] = (c << 4) | (rom[OW + D7] & 0x0F)
    rom[OW + 0x280 + D7] = (rom[OW + 0x280 + D7] & 0xF8) | ((r - 1) & 7)
    rw = rw_code(rom)
    import lol_pictures
    o0 = BANK(0) + lol_pictures.LOAD["hs_rw"] - 0x8000
    assert rom[o0:o0 + 3] == bytes([0x20, 0x00, 0x00])
    rom[o0 + 1:o0 + 3] = bytes([rw & 0xFF, rw >> 8])
    bank, at = put_load(rom)
    import lol_genload as GL
    assert GL.HS_JMP, "lol_genload's no-record exit"
    o6 = BANK(6) + GL.HS_JMP - 0x8000

    def stub(org):
        s = Asm(org)
        s.b(0xA5, 0x0E, 0xC9, 0x0E).br(0xD0, "s_x").b(*V.far(bank, at)).b(*V.far(0, rw))
        s.label("s_x").abs(0x4C, GL.HS_END)
        return s
    from lol_newups import best_in
    sa = best_in(rom, 6, len(stub(0x8000).bytes()), 0x9D00, 0xBE00)
    place(rom, 6, sa, stub(sa).bytes())
    assert rom[o6] == 0x4C
    rom[o6 + 1:o6 + 3] = bytes([sa & 0xFF, sa >> 8])
    persons(rom, notes)
    notes.append(describe() + f"; load bank {bank} ${at:04X}")


