"""Legend of Link: the page's "Start screen" (owner 2026-12-01; seeded builds only, LOL_STARTSCREEN):

  h8      Normal: H8 (the default)
  random  Easy shuffle: one of ZORA's 51 start screens (OW-START-01)
  full    Full shuffle: one of ZORA's 90 (OW-START-02)
  wood    Wood sword cave screen: its screen (OW-START-03; on A15, C4, C16, E6 or G3: the screen below)

As ZORA does it: the overworld's LevelInfo start screen ($6BAD) and Link's start Y (16 * the screen's start row + 13),
and the new start screen swaps its monsters (LevelBlockAttrsC, and D's bit 7) with H8's; then (owner 2026-12-01) the
start screen has no enemies at all (no monsters, no Zora). The game's own code reads the start screen for a new
game, a continue and the level exit fallback (lol_fixes). Before the Race Rom's encoding (the level infos are encoded)."""
import os

LEVELINFO = 0x19310                     # (file) the overworld's LevelInfo
START_Y, START_SCREEN = LEVELINFO + 0x28, LEVELINFO + 0x2F
OW = 0x18410
H8 = 119
MODE = os.environ.get("LOL_STARTSCREEN") or "h8"
assert MODE in ("h8", "random", "full", "wood"), MODE

# ZORA's lists (zora/generate/steps/shuffle_start_screen.py)
START_SCREENS = frozenset({
    24, 28, 29, 39, 40, 41, 43, 44, 45, 58, 59, 61, 66, 70, 71, 72, 73, 74, 75,
    77, 78, 81, 83, 86, 88, 91, 94, 96, 99, 100, 102, 103, 104, 106, 107, 108,
    109, 110, 111, 112, 113, 114, 116, 117, 118, 119, 120, 121, 123, 124, 125})
FULL_START_SCREENS = frozenset({
    0, 1, 2, 3, 4, 5, 6, 7, 9, 10, 11, 12, 13, 15, 16, 17, 18, 19, 20, 21, 22,
    24, 25, 26, 27, 28, 29, 30, 31, 32, 33, 34, 36, 37, 38, 39, 40, 41, 43, 44,
    45, 48, 49, 51, 52, 55, 58, 59, 60, 61, 66, 68, 70, 71, 72, 73, 74, 75, 77,
    78, 81, 83, 86, 88, 91, 94, 96, 99, 100, 102, 103, 104, 106, 107, 108, 109,
    110, 111, 112, 113, 114, 116, 117, 118, 119, 120, 121, 123, 124, 125})
REDIRECTED = frozenset({14, 35, 47, 69, 98})    # a wood sword cave here: start on the screen below
START_ROWS = {9: 7, 10: 10, 11: 10, 16: 7, 17: 7, 44: 10, 57: 10, 60: 10, 66: 10, 67: 10, 82: 5, 92: 5,
              109: 5, 110: 7, 114: 5, 117: 7, 118: 7, 121: 7}


def name(s):
    return "ABCDEFGH"[s // 16] + str(s % 16 + 1)


def pick(rom):
    import lol_fixed
    if not lol_fixed.FIXED or MODE == "h8":
        return None
    if MODE == "wood":
        import lol_entrances as E, lol_genload as GL
        s = E.ENTS[lol_fixed.deal(GL.deal_info(rom)).index(E.WOOD)]
        return s + 16 if s in REDIRECTED else s
    rng = lol_fixed._rng("start screen")
    return rng.choice(sorted(START_SCREENS if MODE == "random" else FULL_START_SCREENS))


def apply(rom, notes):
    s = pick(rom)
    if s is None:
        return
    assert rom[START_SCREEN] == H8, hex(rom[START_SCREEN])
    rom[START_SCREEN] = s
    rom[START_Y] = (16 * START_ROWS.get(s, 8) + 13) & 0xFF
    if s != H8:                         # the monsters: the new start screen's and H8's change places
        c, d = OW + 0x100, OW + 0x180
        rom[c + s], rom[c + H8] = rom[c + H8], rom[c + s]
        bs, bh = rom[d + s] & 0x80, rom[d + H8] & 0x80
        rom[d + s] = (rom[d + s] & 0x7F) | bh
        rom[d + H8] = (rom[d + H8] & 0x7F) | bs
    # (owner 2026-12-01) no enemies at all on the start screen: no monster list, and no Zora (table A bit 3). (After Mix enemy
    # groups: this wins.)
    rom[OW + 0x100 + s] = 0
    rom[OW + 0x180 + s] &= 0x7F
    rom[OW + s] &= 0xF7
    notes.append(f"start screen ({MODE}): {name(s)}, no enemies")
