"""Legend of Link: test-round fixes (owner, 2026-12-01). Seeded builds only: unseeded stays byte for byte as it was.

Level exits (bug 1): going into a level, the game keeps the overworld screen Link came from ($0526) to put him back
there on the way out. Bank 7 $EA11 (the room setup) then also clears it whenever the room it is setting up ($EB) has
the same number as the kept screen - meant for the way back out, but a level whose first room has the number of its
entrance's screen (only the bottom row can: levels start on their bottom row) lost it, and leaving fell back to
the overworld's start screen (H8). The 26 bytes are rewritten in place (bank 7 is full): in a level, the room is
the level's start ($6BAD) and the kept screen stays; on the overworld, the kept screen (cleared then) or the start.
"""
from lol_af import Asm

ROOM_SETUP = 0xEA11                     # bank 7: LDA $10 / BNE / LDA $0526 / ... / STA $EB / CMP $0526 / BNE +5 / ...
ROOM_SETUP_BYTES = bytes.fromhex("a510d007ad2605c9ffd003adad6b85ebcd2605d005a9ff8d2605")


def _exit_screen(rom, notes):
    import lol_v3core as V
    o = V.b7(ROOM_SETUP)
    assert rom[o:o + len(ROOM_SETUP_BYTES)] == ROOM_SETUP_BYTES, rom[o:o + len(ROOM_SETUP_BYTES)].hex()
    a = Asm(ROOM_SETUP)
    a.b(0xA5, 0x10).br(0xD0, "start")                           # a level: its start room, the kept screen kept
    a.abs(0xAD, 0x0526).b(0xC9, 0xFF).br(0xF0, "start")         # the overworld: none kept: the start screen
    a.b(0x85, 0xEB, 0xA9, 0xFF).abs(0x8D, 0x0526).br(0xD0, "done")   # the kept screen (cleared now)
    a.label("start").abs(0xAD, 0x6BAD).b(0x85, 0xEB, 0xEA)
    a.label("done")
    code = a.bytes()
    assert len(code) == len(ROOM_SETUP_BYTES) and a.labels["done"] == ROOM_SETUP + len(code)
    rom[o:o + len(code)] = code
    notes.append(f"level exits: the kept overworld screen survives a first room of the same number (bank 7 ${ROOM_SETUP:04X})")


DOOR_CHARGE = 0x48A0                    # (file) the door repair's charge (vanilla 20)
CAVE_QUOTES = 0x45B2                    # (file) the 20 caves' quote bytes (low 6 bits: 2 x the quote)
QUOTES = 0x4010                         # (file) the quotes' pointer table (bank 1)
DOOR_CAVE, FREE_QUOTE = 7, 8            # quote 8 ("BUY MEDICINE BEFORE YOU GO."): no cave shows it now (the potion
TOLL = "PAY THE TROLL TOLL"             # shops are secrets, lol_choice gave their cave the shops' words)


def _door_repairs(rom, notes):
    """(Owner 2026-12-01) three door repair caves (lol_entrances' deal): a charge of 10-30 rupees, rolled per seed,
    and their words (quote 5, theirs in the original, is a triforce cave's in LoL: quote 8's place takes them)."""
    import lol_fixed
    from zora.rom.serialize.text import _encode_quote
    charge = lol_fixed._rng("door repair").randint(10, 30)
    assert rom[DOOR_CHARGE] == 20, rom[DOOR_CHARGE]
    rom[DOOR_CHARGE] = charge
    p = rom[QUOTES + 2 * FREE_QUOTE] | rom[QUOTES + 2 * FREE_QUOTE + 1] << 8
    o = QUOTES + p - 0x8000
    old = bytes.fromhex("25250b1e2224160e0d120c12170e240b0e0f181b8e252522181e241018ec")   # (the original's bytes)
    assert rom[o:o + len(old)] == old, rom[o:o + len(old)].hex()
    new = bytes(_encode_quote(TOLL, center=True))
    assert len(new) <= len(old)
    rom[o:o + len(new)] = new
    assert all((rom[CAVE_QUOTES + c] & 0x3F) != 2 * FREE_QUOTE for c in range(20))
    rom[CAVE_QUOTES + DOOR_CAVE] = (rom[CAVE_QUOTES + DOOR_CAVE] & 0xC0) | 2 * FREE_QUOTE
    notes.append(f"door repairs: {charge} rupees, '{TOLL}'")


def _dampener(rom, notes):
    """(Owner 2026-12-01) the Magic Dampener's cost: no sword beams (not even at full health) and no wand shot.
    (Its gain, the Wizzrobes' magic at 1/4 heart, is lol_enemies2's harm hook.)
    - MakeSwordShot (bank 7 $F860-$F87C: the beams upgrade's check, then the full-health check) becomes a far call to
      bank 3: C set makes the shot. The dampener: never; else the beams upgrade or ForceSwordShot, or full health.
    - The wand's shot (bank 7 $F816, lol_rodsong's stub: the divining rod's stab only) goes to a bank 7 stub that also
      stops it with the dampener."""
    import lol_v3core as V
    import lol_uptable as T
    from lol_newups import put3
    from lol_af import BANK
    damp, rod = T.bit("magic dampener"), T.bit("divining rod")
    o = V.b7(0xF860)
    assert rom[o] == 0x20 and rom[o + 3:o + 5] == bytes([0xD0, 0x18]) and rom[o + 27:o + 29] == bytes([0x90, 0xD7]), \
        rom[o:o + 29].hex()

    def chk(org):
        a = Asm(org)
        a.label("chk").abs(0xAD, damp[0]).b(0x29, damp[1]).br(0xD0, "no")
        a.abs(0xAD, 0x066B).b(0x29, 0x01).abs(0x0D, 0x0529).br(0xD0, "yes")            # (the beams upgrade, forced)
        a.abs(0xAD, 0x066F).b(0x29, 0x0F, 0x85, 0x00).abs(0xAD, 0x066F).b(0x4A, 0x4A, 0x4A, 0x4A, 0xC5, 0x00)
        a.br(0xD0, "no").abs(0xAD, 0x0670).b(0xC9, 0x80).br(0x90, "no")                  # (all hearts full)
        a.label("yes").b(0x38, 0x60)
        a.label("no").b(0x18, 0x60)
        return a
    c = put3(rom, 3, chk).labels["chk"]
    new = V.far(3, c) + bytes([0xB0, 0xF87D - (0xF860 + 9), 0x60])          # BCS make / RTS (no shot)
    rom[o:o + 29] = new + bytes([0xEA] * (29 - len(new)))
    w = V.b7(0xF816)
    assert rom[w] == 0x20 and rom[w + 3] == 0xEA, rom[w:w + 4].hex()

    def wand(org):
        a = Asm(org)
        a.label("w").b(0xE0, 0x12).br(0xF0, "wd").b(0x68, 0x68).abs(0x4C, 0xF85A)    # (not the wand: the sword's)
        a.label("wd").abs(0xAD, rod[0]).b(0x29, rod[1]).br(0xD0, "stop")
        a.abs(0xAD, damp[0]).b(0x29, damp[1]).br(0xF0, "go")
        a.label("stop").b(0x68, 0x68)
        a.label("go").b(0x60)
        return a
    from lol_af import place
    WAND_AT = 0xBF27                    # (bank 7 is full: the common area, free in banks 0-6, whichever is in)
    code = wand(WAND_AT).bytes()
    assert WAND_AT + len(code) <= 0xBF42, len(code)
    for bank in range(7):
        place(rom, bank, WAND_AT, code)
    rom[w:w + 3] = bytes([0x20, WAND_AT & 0xFF, WAND_AT >> 8])
    notes.append(f"magic dampener: the sword shot's check far-called (bank 3 ${c:04X}), the wand's (common ${WAND_AT:04X})")


GUARD_CHECK = 0x8AA1                    # bank 1: the person init's LDA $0671 / CMP #$FF (a $4B guard: gone with 8 pieces)
WORLD_FLAGS = 0x6BAF                    # the level's room memory's address (2 bytes)
LETTER, B_ITEM, NEW_BUTTONS = 0x0666, 0x0656, 0xF8
GUARD_LETTER_WORDS = ["AN OLD WOMAN CAME BY", "EARLIER, BUT I", "WOULDN'T LET HER IN."]   # (owner 2026-12-01)


def bribe_code(rom):
    """(Owner 2026-12-01) The letter bribes Level 9's guard: in a level, with the letter on B (slot $0F) and B pressed,
    the guard ($4B) takes the letter, opens his shutter and leaves; his room's item bit ($10, no item there) remembers
    it. Bank 3: "bribe" (lol_upgrades' frame hook, in a level with the letter), "gchk" (the guard's init: Z set when he
    goes: 8 pieces, or bribed)."""
    if "bribe" in _CODE:
        return _CODE["bribe"]
    from lol_newups import put3
    import lol_infoshop as _IS
    from lol_saveblock import HINT_BUF
    from lol_modes import HINT_SEL
    import lolpaths, sys
    for q in (lolpaths.ZORA, lolpaths.Q3B):
        if q not in sys.path:
            sys.path.insert(0, q)
    from zora.rom.serialize.text import _encode_quote
    import build_mock as base
    t = bytes(_encode_quote(base.centered(GUARD_LETTER_WORDS)))
    assert len(t) <= 80
    gtext = _IS.scramble(t + bytes(80 - len(t)))

    def build(org):
        a = Asm(org)
        a.label("gchk").abs(0xAD, 0x0671).b(0xC9, 0xFF).br(0xF0, "gc_r")
        a.abs(0xAD, WORLD_FLAGS).b(0x85, 0x00).abs(0xAD, WORLD_FLAGS + 1).b(0x85, 0x01).b(0xA4, 0xEB)
        a.b(0xB1, 0x00, 0x29, 0x10).br(0xD0, "gc_go").abs(0xAD, LETTER).br(0xF0, "gc_no")
        # (owner 2026-12-01) with the letter he has other words
        a.b(0x8A, 0x48, 0xA0, 0x00, 0xA2, 0x00)
        _IS.unscramble(a, "gc_t", "gtext", HINT_BUF, 80)
        a.b(0x68, 0xAA, 0xA9, HINT_SEL).abs(0x8D, 0x0415)
        a.label("gc_no").b(0xA9, 0x01, 0x60)                              # (Z clear: he stays)
        a.label("gc_go").b(0xA9, 0x00)                                     # (Z set: he goes)
        a.label("gc_r").b(0x60)
        a.label("gtext").b(*gtext)
        a.label("bribe").abs(0xAD, B_ITEM).b(0xC9, 0x0F).br(0xD0, "br_r").b(0xA5, NEW_BUTTONS, 0x29, 0x40)
        a.br(0xF0, "br_r").b(0xA2, 0x01)
        a.label("br_l").abs(0xBD, 0x034F).b(0xC9, 0x4B).br(0xF0, "br_go").b(0xE8, 0xE0, 0x0C).br(0xD0, "br_l")
        a.label("br_r").b(0x60)
        a.label("br_go").b(0xA9, 0x00).abs(0x8D, LETTER)
        a.abs(0xAD, WORLD_FLAGS).b(0x85, 0x00).abs(0xAD, WORLD_FLAGS + 1).b(0x85, 0x01).b(0xA4, 0xEB)
        a.b(0xB1, 0x00, 0x09, 0x10, 0x91, 0x00)
        a.b(0xA9, 0x01).abs(0x8D, 0x04CE).b(0xA9, 0x00, 0x95, 0xAC).abs(0x20, 0xFEB1)
        a.b(0xA9, 0x04).abs(0x8D, 0x0602).b(0x60)                          # (the secret's tune)
        return a
    L = put3(rom, 3, build).labels
    _CODE["bribe"] = L
    return L


_CODE = {}

GIBDO, RUSH_SPEED, GIBDO_SPEED = 0x30, 0x70, 0x28   # (owner 2026-12-01) the rope's charge ($60) one step faster
RUSH_DIR = 0x03F8                       # per slot: the direction a rush started in (the rope's own use of it)


def gibdo_code(rom):
    """(Owner 2026-12-01) Orange Gibdos rush like Ropes, one step faster: every frame in a level (lol_upgrades' frame
    hook), each leveled Gibdo that isn't rushing and is lined up with Link (within 8 px) turns to him and runs at
    RUSH_SPEED; the rush ends when its direction changes (a wall, or the walker's own turn), back to its speed."""
    if "gfr" in _CODE:
        return _CODE["gfr"]
    import lol_fixed
    from lol_newups import put3
    HVE = 0x016F

    def build(org):
        a = Asm(org)
        a.label("gfr").abs(0xAD, HVE).b(0xC9, lol_fixed.LV["gibdo"]).br(0x90, "g_x").b(0xA2, 0x01)
        a.label("g_l").abs(0xBD, 0x034F).b(0xC9, GIBDO).br(0xD0, "g_n")
        a.abs(0xBD, 0x03BC).b(0xC9, RUSH_SPEED).br(0xD0, "g_w")
        a.b(0xB5, 0x98).abs(0xDD, RUSH_DIR).br(0xF0, "g_n")                     # rushing: still its way
        a.b(0xA9, GIBDO_SPEED).abs(0x9D, 0x03BC).br(0xD0, "g_n")                # turned: the rush ends
        a.label("g_w").b(0xA5, 0x70, 0x38, 0xF5, 0x70).br(0xB0, "g_ax").b(0x49, 0xFF, 0x69, 0x01)
        a.label("g_ax").b(0xC9, 0x08).br(0xB0, "g_h")
        a.b(0xA0, 0x08, 0xA5, 0x84, 0xD5, 0x84).br(0x90, "g_go").b(0xA0, 0x04).br(0xD0, "g_go")   # up / down
        a.label("g_h").b(0xA5, 0x84, 0x38, 0xF5, 0x84).br(0xB0, "g_ay").b(0x49, 0xFF, 0x69, 0x01)
        a.label("g_ay").b(0xC9, 0x08).br(0xB0, "g_n")
        a.b(0xA0, 0x02, 0xA5, 0x70, 0xD5, 0x70).br(0x90, "g_go").b(0xA0, 0x01)                    # left / right
        a.label("g_go").b(0x94, 0x98, 0x98).abs(0x9D, RUSH_DIR).b(0xA9, RUSH_SPEED).abs(0x9D, 0x03BC)
        a.label("g_n").b(0xE8, 0xE0, 0x0C).br(0xD0, "g_l")
        a.label("g_x").b(0x60)
        return a
    L = put3(rom, 3, build).labels
    _CODE["gfr"] = L
    return L


def _bribe(rom, notes):
    from lol_newups import free_in
    import lol_v3core as V
    from lol_af import place, patch
    L = bribe_code(rom)
    stub = V.far(3, L["gchk"]) + bytes([0x60])
    n = len(stub)
    try:
        at = free_in(rom, 1, n, 0x8D00, 0xB800 - n)
    except AssertionError:
        at = free_in(rom, 1, n, 0x8D00)
    place(rom, 1, at, stub)
    patch(rom, 1, GUARD_CHECK, bytes([0xAD, 0x71, 0x06, 0xC9, 0xFF]), bytes([0x20, at & 0xFF, at >> 8, 0xEA, 0xEA]))
    notes.append(f"the letter's bribe: Level 9's guard (bank 3 ${L['bribe']:04X}; his init's check, bank 1 ${at:04X})")


def apply(rom: bytearray, notes: list) -> None:
    import lol_fixed
    if not lol_fixed.FIXED:
        return
    _exit_screen(rom, notes)
    _door_repairs(rom, notes)
    _dampener(rom, notes)
    _bribe(rom, notes)
