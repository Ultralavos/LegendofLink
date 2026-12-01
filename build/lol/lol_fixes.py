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


def apply(rom: bytearray, notes: list) -> None:
    import lol_fixed
    if not lol_fixed.FIXED:
        return
    _exit_screen(rom, notes)
    _door_repairs(rom, notes)
