"""Legend of Link: the shrine secrets (owner 2026-11-29; seeded games only). Half the seeds get one, the other half
none; one that gets one has one of five, each as likely. Each appears once Link has taken all four shrine prizes
(A-D: lol_bombup's rec, bit 7 of the odds' saved bytes 11-14); before that its screen is as ever.

  island  the East Island: C16's rock wall opens west (column 0, row 6), land runs west through C15 (row 6, columns
          12-15) and south down column 12 into D15's lake, to stairs at row 2 (the shore isn't reached)
  d3      east of the graveyard: four dead bushes on D3's sand (row 7, columns 4, 6, 8, 10); the recorder flashes on
          one (the seed's): playing it on D3 turns that bush into stairs (no whirlwind there then; before the four
          prizes, and once found, the recorder is as ever)
  h11     three rocks in a triangle in H11's bowl (7,3), (6,5), (8,5); the power bracelet blinks on one (the seed's):
          pushed outward (up / left / right, with the bracelet) it moves one square, and stairs show in the middle (7,4)
  c11     the desert: a bomb blinks on the north wall (10,1), a dead bush south-west and south-east of it; a bomb's
          blast there opens a cave
  f14     the forest crossroads: a bush in the middle (7,5) with a red candle blinking on it; only the red candle's
          fire burns it, to stairs
Every one leads to the same take-any cave (pick one of three; lol_heavy's caves, the destination written as Link goes
in): silver arrows, red ring, magic key; each one Link has gives way to the next of (Upgrade mix, fewer than 3
upgrades: the next tier 3 upgrade of his line), blue book, bow, bomb upgrade that he doesn't have, else a red potion.
Each has its own old man hint, in one hint cave of the seeds that have it (never in the random pool). Found secrets
stay found (the screen's world flags bit 7). Not in the manual, not on the tracker.

How: LayoutRoomOrCaveOW (bank 5)'s loop end jumps to a stub (lol_heavy.tileobj_reset): after a screen's squares are
in PlayAreaTiles, on the secret's screen with the four prizes, its squares are written over them (bank 3, far-
called), the found ones too once it is found. The frame hook (lol_upgrades', bank 0: only on the secret's screen)
far-calls FRAME: the blinking mark and the trigger (bomb blast, red candle flame, the push); the recorder goes through
WieldFlute's whirlwind call (bank 7 $EFC0, chained). A reveal sets the flag, plays the secret tune, writes the
squares to PlayAreaTiles at once and to the screen one a frame. RAM: STEP $017D (squares left to draw), PUSHC $017E.
LOL_SSECRET=island / d3 / h11 / c11 / f14 / none forces one (tests; LOL_ISLAND=1 is island)."""
import os
import random
from lol_af import Asm, BANK, place

C15, C16, D15, D3, H11, C11, F14 = 0x2E, 0x2F, 0x3E, 0x32, 0x7A, 0x2A, 0x5D
KINDS = ("island", "d3", "h11", "c11", "f14")
PLAY = 0x6530                           # PlayAreaTiles: 22 tiles a column, column-major
PRIZES = 0x606A + 11                    # lol_odds STORE + 11: shrines A-D's saved bytes (bit 7: the prize taken)
WORLD_FLAGS = 0x6BAF
STEP, PUSHC = 0x017D, 0x017E
PUSH_FRAMES = 24
OW = 0x18410
SQ_TABLE_PRIMARY, SQ_TABLE_SECONDARY = 0xA97C, 0xA9B4    # bank 5: a square's first tile / its four tiles (< $10)
OAM = 0x02FC                            # (the last sprite, as lol_discovery's marks: never on these screens)
QUOTES = {"island": "THE EAST ISLAND IS WORTH A VISIT WITH ALL FOUR SHRINE PRIZES",
          "d3": "LOOK EAST OF THE GRAVEYARD WITH ALL FOUR SHRINE PRIZES",
          "h11": "NEW ROCKS EMERGE IN THE SOUTH WITH ALL FOUR SHRINE PRIZES",
          "c11": "YOU'LL FIND SOMETHING IN THE DESERT WITH ALL FOUR SHRINE PRIZES",
          "f14": "RETURN TO THE FOREST CROSSROADS WITH ALL FOUR SHRINE PRIZES"}
# the marks' sprites (item tiles, always in the sprite table): (tile, attributes)
MARK = {"d3": (0x24, 0x02), "h11": (0x4E, 0x02), "c11": (0x34, 0x01), "f14": (0x26, 0x02)}

# squares: 05 water, 0E sand / floor, 06-09 water with land above / below / left / right, 15 water with land above
# and left, 12 stairs, 13 a rock, 19 a bush / tree, 0C a cave, 37 the desert's sand, 1B rock wall
SAND, W_UP, W_DOWN, W_LEFT, W_RIGHT, W_UPLEFT, STAIR = 0x0E, 0x06, 0x07, 0x08, 0x09, 0x15, 0x12
ROCK, BUSH, CAVE, DESERT, WALL = 0x13, 0x19, 0x0C, 0x37, 0x1B
ALWAYS, UNFOUND, FOUND, FOUND_UP, FOUND_DOWN = 0, 1, 2, 3, 4    # (FOUND_UP / _DOWN: H11's pushed rock, flags bit 6)


def _seed():
    return os.environ.get("LOL_SEED") or os.environ.get("LOL_SET_SEED") or "0"


def _kind():
    import lol_fixed
    if not lol_fixed.FIXED:
        return None
    forced = os.environ.get("LOL_SSECRET")
    if forced:
        return None if forced == "none" else forced
    if os.environ.get("LOL_ISLAND") in ("0", "1"):
        return "island" if os.environ["LOL_ISLAND"] == "1" else None
    r = random.Random(f"lol shrine secret {_seed()}")
    if r.random() < 0.5:
        return None
    return KINDS[r.randrange(len(KINDS))]


KIND = _kind()
assert KIND in (None,) + KINDS, KIND
ACTIVE = KIND is not None
QUOTE = QUOTES.get(KIND)
_PICK = random.Random(f"lol shrine secret pick {_seed()}")

# per kind: SQUARES (screen, column, row, square, when), the vanilla square each covers (for the check), the cave's
# screen and square (stairs / cave), the mark's square, the push's direction
ROOM = CAVE_ROOM = None
SQUARES, WAS, STAIRS, MARK_AT, PUSH, EXIT = [], {}, None, None, None, None
# EXIT: where Link stands coming back out (owner: a safe square; the island's on D15's south shore)
if KIND == "island":
    X = 12
    CAVE_ROOM, ROOM = D15, None
    SQUARES = [(C16, 0, 6, SAND, ALWAYS)]
    SQUARES += [(C15, X - 1, r, W_RIGHT, ALWAYS) for r in range(6, 11)]
    SQUARES += [(C15, c, 5, W_DOWN, ALWAYS) for c in range(X, 16)]
    SQUARES += [(C15, c, 6, SAND, ALWAYS) for c in range(X, 16)]
    SQUARES += [(C15, X, r, SAND, ALWAYS) for r in range(7, 11)]
    SQUARES += [(C15, X + 1, 7, W_UPLEFT, ALWAYS)] + [(C15, c, 7, W_UP, ALWAYS) for c in range(X + 2, 16)]
    SQUARES += [(C15, X + 1, r, W_LEFT, ALWAYS) for r in range(8, 11)]
    SQUARES += [(D15, X - 1, r, W_RIGHT, ALWAYS) for r in range(0, 3)]
    SQUARES += [(D15, X, 0, SAND, ALWAYS), (D15, X, 1, SAND, ALWAYS), (D15, X, 2, STAIR, ALWAYS),
                (D15, X, 3, W_UP, ALWAYS)]
    SQUARES += [(D15, X + 1, r, W_LEFT, ALWAYS) for r in range(0, 3)]
    WAS = {s[:3]: (WALL if s[0] == C16 else (0x07 if s[:3] == (D15, X, 4) else 0x05)) for s in SQUARES}
    STAIRS, EXIT = (X, 2), (X, 5)
elif KIND == "d3":
    ROOM = CAVE_ROOM = D3
    bushes = [(4, 7), (6, 7), (8, 7), (10, 7)]
    sec = bushes[_PICK.randrange(4)]
    SQUARES = [(D3, c, r, BUSH, UNFOUND if (c, r) == sec else ALWAYS) for c, r in bushes]
    SQUARES += [(D3, sec[0], sec[1], STAIR, FOUND)]
    WAS = {(D3, c, r): SAND for c, r in bushes}
    STAIRS = MARK_AT = sec
    EXIT = (sec[0], 6)
elif KIND == "h11":
    ROOM = CAVE_ROOM = H11
    rocks = [(7, 3), (6, 5), (8, 5)]
    sec = (6, 5)                        # (owner: the far left one, pushed up or down; bit 6 of the flags: down)
    SQUARES = [(H11, c, r, ROCK, UNFOUND if (c, r) == sec else ALWAYS) for c, r in rocks]
    SQUARES += [(H11, 6, 5, SAND, FOUND), (H11, 7, 4, STAIR, FOUND), (H11, 6, 4, ROCK, FOUND_UP),
                (H11, 6, 6, ROCK, FOUND_DOWN)]
    WAS = {(H11, c, r): SAND for c, r in rocks + [(7, 4), (6, 4), (6, 6)]}
    STAIRS, MARK_AT, EXIT = (7, 4), sec, (7, 5)
elif KIND == "c11":
    ROOM = CAVE_ROOM = C11
    SQUARES = [(C11, 9, 2, BUSH, ALWAYS), (C11, 11, 2, BUSH, ALWAYS), (C11, 10, 1, CAVE, FOUND)]
    WAS = {(C11, 9, 2): DESERT, (C11, 11, 2): DESERT, (C11, 10, 1): WALL}
    STAIRS = MARK_AT = (10, 1)
    EXIT = (10, 1)                      # (a cave mouth: Link walks out of it as from any cave, ending in the mouth)
elif KIND == "f14":
    ROOM = CAVE_ROOM = F14
    SQUARES = [(F14, 7, 5, BUSH, UNFOUND), (F14, 7, 5, STAIR, FOUND)]
    WAS = {(F14, 7, 5): SAND}
    STAIRS = MARK_AT = (7, 5)
    EXIT = (7, 6)


def _sale():
    """(Owner 2026-12-01) 1 in 5 of the seeds with a secret: a triforce for sale in its cave, in the magic key's place;
    the seed rolls 1-3 pieces (50 rupees each, prorated to the pieces Link doesn't have). 0: none.
    LOL_TRISALE=n forces n (tests)."""
    import lol_fixed
    if not ACTIVE or not lol_fixed.FIXED:
        return 0
    f = os.environ.get("LOL_TRISALE")
    if f is not None:
        return int(f)
    r = lol_fixed._rng("triforce sale")
    return r.randint(1, 3) if r.randrange(5) == 0 else 0


SALE = _sale()
SALE_N = 0x0141                         # (stack page, unused) the pieces this visit sells (0: none)
SALE_PRICE = 50


def describe():
    if not ACTIVE:
        return "shrine secret: none this seed"
    n = lambda s: "ABCDEFGH"[s // 16] + str(s % 16 + 1)
    return f"shrine secret: {KIND} ({n(CAVE_ROOM)} {STAIRS}, after the four shrine prizes)" + \
        (f"; a triforce for sale: {SALE} pieces" if SALE else "")


def quote_index():
    """The secret's quote's index among the hint quotes (lol_genload.hint_quotes appends it after the seed's lines)."""
    import lol_genload as GL
    return len(GL.hint_lines())


def hint_cave(caves):
    """Which of the hint caves (their STORE indexes) tells of the secret."""
    return random.Random(f"lol east island hint {_seed()}").choice(caves)


def _quads(rom):
    b5 = BANK(5) - 0x8000
    out = {}
    for sq in {s[3] for s in SQUARES}:
        if sq < 0x10:
            o = b5 + SQ_TABLE_SECONDARY + 4 * sq
            out[sq] = tuple(rom[o:o + 4])
        else:
            t = rom[b5 + SQ_TABLE_PRIMARY + sq]
            out[sq] = (t, t + 1, t + 2, t + 3)
    return out


def check(rom):
    """The screens are as the design expects (what each square covers; no cave at the cave's screen)."""
    import sys
    import lolpaths
    if lolpaths.ZORA not in sys.path:
        sys.path.insert(0, lolpaths.ZORA)
    from zora.rom.vanilla_overworld import layouts as L
    from zora.rom.vanilla_overworld.tables import ROOM_LAYOUTS_OW
    ta = bytes(rom).index(ROOM_LAYOUTS_OW.read(rom))
    heaps = L._heap_starts(rom)
    for (s, c, r), want in WAS.items():
        code = rom[OW + 0x180 + s] & 0x7F
        col = L._column(rom, heaps[rom[ta + code * 16 + c] >> 4], rom[ta + code * 16 + c] & 15)
        assert col[r] == want, (hex(s), c, r, hex(col[r]))
    assert rom[OW + 0x80 + CAVE_ROOM] >> 2 == 0, "the cave's screen has a cave"


_CODE = {}


def code(rom):
    """Bank 3: "isl" (far-called from the layout hook): the squares, on their screens once the four prizes are taken;
    "fr" (from the frame hook, on the secret's screen): the mark and the trigger; "rec" (the recorder's: C set when it
    revealed the secret, no whirlwind)."""
    if "isl" in _CODE:
        return _CODE
    q = _quads(rom)
    kinds = sorted(q)
    offs = [PLAY + s[1] * 44 + s[2] * 2 for s in SQUARES]
    found = [i for i, s in enumerate(SQUARES) if s[4] == FOUND]

    def build(org):
        a = Asm(org)
        # isl: each square of this screen: always; while not found; once found
        a.label("isl").b(0xA5, 0x10).br(0xD0, "i_r")
        a.b(0xA5, 0x12, 0xC9, 0x0B).br(0xF0, "i_r").b(0xC9, 0x10).br(0xF0, "i_r")   # (a cave's inside: the same loop)
        a.abs(0xAD, PRIZES).abs(0x2D, PRIZES + 1).abs(0x2D, PRIZES + 2).abs(0x2D, PRIZES + 3).br(0x10, "i_r")
        a.b(0xA5, 0x0C, 0x48, 0xA5, 0x0D, 0x48)
        a.abs(0x20, "flag2").abs(0x8D, PUSHC)                                  # (PUSHC: flags & $C0)
        a.b(0xA2, len(SQUARES) - 1)
        a.label("i_l").abs(0xBD, "rm").b(0xC5, 0xEB).br(0xD0, "i_n")
        a.abs(0xBD, "wh").br(0xF0, "i_go").b(0xC9, UNFOUND).br(0xD0, "i_f")
        a.abs(0xAD, PUSHC).br(0x30, "i_n").br(0x10, "i_go")
        a.label("i_f").abs(0xAD, PUSHC).br(0x10, "i_n").abs(0x20, "fok").br(0xD0, "i_n")
        a.label("i_go").abs(0x20, "wpl")
        a.label("i_n").b(0xCA).br(0x10, "i_l")
        a.b(0xA9, 0x00).abs(0x8D, PUSHC).abs(0x8D, STEP)
        a.b(0x68, 0x85, 0x0D, 0x68, 0x85, 0x0C)
        a.label("i_r").b(0x60)
        # wpl: square X into PlayAreaTiles ($0C/$0D used; X kept)
        a.label("wpl").abs(0xBD, "lo").b(0x85, 0x0C).abs(0xBD, "hi").b(0x85, 0x0D)
        a.b(0x8A, 0x48).abs(0xBD, "qi").b(0xAA)
        for k, off in enumerate((0, 1, 22, 23)):
            a.b(0xA0, off).abs(0xBD, f"q{k}").b(0x91, 0x0C)
        a.b(0x68, 0xAA, 0x60)
        # fok: square X, a found one (wh 2-4), drawn now? (state in PUSHC: bit 6 down) Z set: yes
        a.label("fok").abs(0xBD, "wh").b(0xC9, FOUND_UP).br(0x90, "k_y").br(0xF0, "k_up")
        a.abs(0xAD, PUSHC).b(0x29, 0x40).b(0x49, 0x40, 0x60)                   # (down: bit 6 set -> Z)
        a.label("k_up").abs(0xAD, PUSHC).b(0x29, 0x40, 0x60)                  # (up: bit 6 clear -> Z)
        a.label("k_y").b(0xA9, 0x00, 0x60)
        a.label("flag2").abs(0x20, "flag").b(0xB1, 0x0C, 0x29, 0xC0, 0x60)
        # flag: A = this screen's world flags & $80 (Z set: not found); $0C/$0D used
        a.label("flag").abs(0xAD, WORLD_FLAGS).b(0x85, 0x0C).abs(0xAD, WORLD_FLAGS + 1).b(0x85, 0x0D)
        a.b(0xA4, 0xEB, 0xB1, 0x0C, 0x29, 0x80, 0x60)
        if ROOM is not None:
            c, r = MARK_AT
            sx, sy = c * 16, 0x40 + r * 16
            # fr (the frame hook, on ROOM): play only; the four prizes; found: draw what's left; else mark, trigger
            a.label("fr").b(0xA5, 0x12, 0xC9, 0x05).br(0xF0, "f_p").b(0x60)
            a.label("f_p").abs(0xAD, PRIZES).abs(0x2D, PRIZES + 1).abs(0x2D, PRIZES + 2).abs(0x2D, PRIZES + 3)
            a.br(0x30, "f_go").b(0x60)
            a.label("f_go")
            a.b(0xA5, 0x0C, 0x48, 0xA5, 0x0D, 0x48)
            a.abs(0x20, "flag").br(0xD0, "f_fd").abs(0x4C, "f_nf")
            a.label("f_fd").abs(0x20, "flag2").abs(0x8D, PUSHC)
            a.label("f_st").abs(0xAD, STEP).br(0xD0, "f_s1").abs(0x4C, "f_out")
            a.label("f_s1").abs(0xCE, STEP).abs(0xAE, STEP)
            a.abs(0xBD, "wh").b(0xC9, FOUND).br(0x90, "f_st").abs(0x20, "fok").br(0xD0, "f_st")
            a.b(0x8A, 0xA8).abs(0x20, "wppu").b(0xA9, 0x00).abs(0x8D, PUSHC)
            a.abs(0x4C, "f_out")
            a.label("f_nf")
            tile, attr = MARK[KIND]
            a.b(0xA5, 0x15, 0x29, 0x08).br(0xF0, "f_nm")                      # (blinking: 8 frames on, 8 off)
            a.b(0xA9, (sy - 1) & 0xFF).abs(0x8D, OAM).b(0xA9, tile).abs(0x8D, OAM + 1)
            a.b(0xA9, attr).abs(0x8D, OAM + 2).b(0xA9, sx + 4).abs(0x8D, OAM + 3)
            a.label("f_nm")
            if KIND == "c11":                   # a bomb blasting ($13) in slot $10 / $11 within 16 px of the square
                a.b(0xA2, 0x11)
                a.label("w_l").b(0xB5, 0xAC, 0xC9, 0x13).br(0xD0, "w_n")
                a.b(0xB5, 0x70, 0x38, 0xE9, sx).abs(0x20, "abs").b(0xC9, 0x10).br(0xB0, "w_n")
                a.b(0xB5, 0x84, 0x38, 0xE9, sy).abs(0x20, "abs").b(0xC9, 0x14).br(0xB0, "w_n")
                a.b(0xA9, 0x00).abs(0x20, "reveal").abs(0x4C, "f_out")
                a.label("w_n").b(0xCA, 0xE0, 0x10).br(0xB0, "w_l")
            elif KIND == "f14":                 # a flame ($20+) in slot $10 / $11 on the square, with the red candle
                a.abs(0xAD, 0x065B).b(0xC9, 0x02).br(0x90, "f_out").b(0xA2, 0x11)
                a.label("w_l").b(0xB5, 0xAC, 0xC9, 0x20).br(0x90, "w_n")
                a.b(0xB5, 0x70, 0x38, 0xE9, sx).abs(0x20, "abs").b(0xC9, 0x10).br(0xB0, "w_n")
                a.b(0xB5, 0x84, 0x38, 0xE9, sy).abs(0x20, "abs").b(0xC9, 0x10).br(0xB0, "w_n")
                a.b(0xA9, 0x00).abs(0x20, "reveal").abs(0x4C, "f_out")
                a.label("w_n").b(0xCA, 0xE0, 0x10).br(0xB0, "w_l")
            elif KIND == "h11":                 # Link, with the bracelet, pressing up / down into it PUSH_FRAMES frames
                a.abs(0xAD, 0x0665).br(0xF0, "p_0")
                for btn, ly, nm in ((0x08, sy + 5, "up"), (0x04, sy - 19, "dn")):
                    a.b(0xA5, 0xFA, 0x29, btn).br(0xF0, f"p_s{nm}")
                    a.b(0xA5, 0x70, 0x38, 0xE9, sx & 0xFF).abs(0x20, "abs").b(0xC9, 0x05).br(0xB0, f"p_s{nm}")
                    a.b(0xA5, 0x84, 0x38, 0xE9, ly & 0xFF).abs(0x20, "abs").b(0xC9, 0x05).br(0x90, f"p_in{nm}")
                    a.label(f"p_s{nm}")
                a.label("p_0").b(0xA9, 0x00).abs(0x8D, PUSHC).abs(0x4C, "f_out")
                for nm, down in (("up", 0), ("dn", 0x40)):
                    a.label(f"p_in{nm}").abs(0xEE, PUSHC).abs(0xAD, PUSHC).b(0xC9, PUSH_FRAMES).br(0x90, f"p_w{nm}")
                    a.b(0xA9, down).abs(0x20, "reveal").abs(0x4C, "f_out")
                    a.label(f"p_w{nm}").abs(0x4C, "f_out")
            a.label("f_out").b(0x68, 0x85, 0x0D, 0x68, 0x85, 0x0C)
            a.label("f_x").b(0x60)
            # reveal: the flag, the secret tune, the found squares into PlayAreaTiles now, onto the screen one a frame
            a.label("reveal").b(0x09, 0x80).abs(0x8D, PUSHC)                 # (A: bits to set besides $80)
            a.abs(0xAD, WORLD_FLAGS).b(0x85, 0x0C).abs(0xAD, WORLD_FLAGS + 1).b(0x85, 0x0D)
            a.b(0xA4, 0xEB, 0xB1, 0x0C).abs(0x0D, PUSHC).b(0x91, 0x0C).b(0xA9, 0x04).abs(0x8D, 0x0602)
            a.b(0xA2, len(SQUARES) - 1)
            a.label("rv_l").abs(0xBD, "wh").b(0xC9, FOUND).br(0x90, "rv_n").abs(0x20, "fok").br(0xD0, "rv_n")
            a.abs(0x20, "wpl")
            a.label("rv_n").b(0xCA).br(0x10, "rv_l")
            a.b(0xA9, len(SQUARES)).abs(0x8D, STEP).b(0xA9, 0x00).abs(0x8D, PUSHC).b(0x60)
            # wppu: square Y onto the screen (the tile buffer: two columns of two)
            a.label("wppu").b(0x98, 0xAA).abs(0xAC, 0x0301)                 # (X: the square; Y: the buffer's end)
            a.abs(0xBD, "ph").abs(0x99, 0x0302).abs(0x99, 0x0307)
            a.abs(0xBD, "pl").abs(0x99, 0x0303).b(0x18, 0x69, 0x20).abs(0x99, 0x0308)
            a.b(0xA9, 0x02).abs(0x99, 0x0304).abs(0x99, 0x0309)
            a.abs(0xBD, "qi").b(0xAA)
            a.abs(0xBD, "q0").abs(0x99, 0x0305).abs(0xBD, "q2").abs(0x99, 0x0306)
            a.abs(0xBD, "q1").abs(0x99, 0x030A).abs(0xBD, "q3").abs(0x99, 0x030B)
            a.b(0xA9, 0xFF).abs(0x99, 0x030C).b(0x98, 0x18, 0x69, 0x0A).abs(0x8D, 0x0301).b(0x60)
            a.label("abs").br(0xB0, "a_r").b(0x49, 0xFF, 0x69, 0x01)
            a.label("a_r").b(0x60)
            # rec (the recorder, WieldFlute's whirlwind call): on ROOM with the prizes, not found: reveal, C set
            a.label("rec").b(0xA5, 0x10).br(0xD0, "r_no").b(0xA5, 0xEB, 0xC9, ROOM).br(0xD0, "r_no")
            a.abs(0xAD, PRIZES).abs(0x2D, PRIZES + 1).abs(0x2D, PRIZES + 2).abs(0x2D, PRIZES + 3).br(0x10, "r_no")
            a.b(0xA5, 0x0C, 0x48, 0xA5, 0x0D, 0x48).abs(0x20, "flag").br(0xD0, "r_f")
            a.b(0xA9, 0x00).abs(0x20, "reveal").b(0x68, 0x85, 0x0D, 0x68, 0x85, 0x0C, 0x38, 0x60)
            a.label("r_f").b(0x68, 0x85, 0x0D, 0x68, 0x85, 0x0C)
            a.label("r_no").b(0x18, 0x60)
            pp = [0x2100 + s[2] * 64 + 2 * s[1] for s in SQUARES]
            a.label("pl").b(*[p & 0xFF for p in pp])
            a.label("ph").b(*[p >> 8 for p in pp])
        a.label("rm").b(*[s[0] for s in SQUARES])
        a.label("wh").b(*[s[4] for s in SQUARES])
        a.label("lo").b(*[o & 0xFF for o in offs])
        a.label("hi").b(*[o >> 8 for o in offs])
        a.label("qi").b(*[kinds.index(s[3]) for s in SQUARES])
        for k in range(4):
            a.label(f"q{k}").b(*[q[s][k] for s in kinds])
        return a
    from lol_newups import put3
    a = put3(rom, 3, build)
    _CODE.update(a.labels)
    return _CODE


def apply_rom(rom: bytearray, notes: list) -> None:
    """The cave's exit (EXIT: where Link comes back out);
    D3's recorder: WieldFlute's whirlwind call chained through "rec"."""
    if not ACTIVE:
        notes.append(describe())
        return
    check(rom)
    c, r = EXIT                         # (the exit row puts Link one square below it)
    rom[OW + CAVE_ROOM] = (c << 4) | (rom[OW + CAVE_ROOM] & 0x0F)
    rom[OW + 0x280 + CAVE_ROOM] = (rom[OW + 0x280 + CAVE_ROOM] & 0xF8) | ((r - 1) & 7)
    if KIND == "d3":
        import lol_v3core as V
        from lol_newups import free_in
        rec = code(rom)["rec"]
        b7 = BANK(7) - 0xC000
        old = rom[b7 + 0xEFC0] | rom[b7 + 0xEFC1] << 8

        def bstub(o):
            s = Asm(o)
            s.b(*V.far(3, rec)).br(0xB0, "r").abs(0x4C, old)
            s.label("r").b(0x60)
            return s
        sa = free_in(rom, 1, len(bstub(0x8000).bytes()), 0xB000)
        place(rom, 1, sa, bstub(sa).bytes())
        rom[b7 + 0xEFC0:b7 + 0xEFC2] = bytes([sa & 0xFF, sa >> 8])
    notes.append(describe())
