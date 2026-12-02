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

import lol_fixed as _LFX
GIBDO, RUSH_SPEED, GIBDO_SPEED = 0x30, (0x60 if _LFX.FIXED else 0x70), 0x28   # (owner 2026-12-01) the rope's charge ($60); (later that day: a step
                                                    #  slower than $70, Jewelry Breakers too)
RUSH_DIR = 0x03F8                       # per slot: the direction a rush started in (the rope's own use of it)
JSLOT = 0x0142                          # (stack page, unused) a Jewelry Breaker's slot just blown (0: none; $80: a
                                        # Sword-Eater's)
LIKELIKE, SE_HP, LL_SPEED, LL_RUSH = 0x17, 0xF0, 0x20, 0x60   # Sword-Eaters: 15 health, the Rope's speeds
XP_SE, XP_LL = 14, 8
BROKE, BROKE_RING, BROKE_SWORD = 0x607C, 0x40, 0x80   # (owner 2026-12-01: saved; lol_odds' STORE + 18,
# whose low 6 bits are lol_upgrades' cave ranks) a Jewelry Breaker broke the red ring / a Sword-Eater ate the magical
# sword: from then on only old men and shops give it back, after everything else on their line (lol_odds' engine)
MARK, LASTROOM = 0x0150, 0x015C
PRIME = 0x015D                          # (the decoder's scratch) a Sword-Eater done holding Link (its slot; 0 none):
                                        # its touch next frame is the explosion (lol_enemies2's harm)         # (the decoder's scratch, unused in play) per slot: a Sword-Eater set up
KEESE, KEESE2, ZOL, GEL, GEL2 = 0x1B, 0x1D, 0x13, 0x14, 0x15   # (owner 2026-12-01) leveled: the blue and black
# keese (not the Vires' red), Zols, the Gels a Zol splits into ($14: they become Zols) and the rooms' own ($15)
KEESE_CAP, GEL_TIME, ZOL_REGEN, XP_KEESE = 7, (240 if _LFX.FIXED else 90), 15, 7   # (owner 2026-12-01, seeded:
                                        #  a split Gel waits 4 seconds)
GEL_N = GEL_TIME // 2 if _LFX.FIXED else GEL_TIME                   # (its count: every other frame, so it stays below MARK's $A5-$BF marks)
NOXP_TYPE = 0x4E                        # past lol_build's XP table: no XP; not one the death code skips counting


def gibdo_code(rom):
    """(Owner 2026-12-01) every frame (lol_upgrades' frame hook), bank 3:
    - orange Gibdos (leveled, in a level) rush like Ropes, one step faster: lined up with Link (within 8 px) one
      turns to him and runs at RUSH_SPEED until its direction changes (a wall, or the walker's own turn);
    - Jewelry Breakers: with the red ring (not the Heart Ring) the gibdos' frame is drawn with palette 3 (the
      level's), and a rushing one that touches Link explodes (lol_enemies2's harm hook); here, the frame after, his
      ring turns blue (and his color) and its drops are a gibdo's;
    - Sword-Eater Like Likes: with the magical sword (not the blue like likes upgrade), in a level: palette 3, 15
      health (set the first frame each is seen in a room: MARK), the Rope's rush ($60), 14 XP (the difference added
      when one dies of its wounds); one that catches Link eats the sword and explodes (the harm hook; drops: the
      Rope's)."""
    if "gfr" in _CODE:
        return _CODE["gfr"]
    import lol_fixed
    from lol_newups import put3
    HVE = 0x016F
    from lol_af import BANK
    import lol_hshrine as _HS
    PALT = 0x76DF                                       # WRAM: the frames' palettes
    w1 = lambda c: rom[BANK(1) + c + 0x3870 - 0x8000]
    GF = w1(0x7594 + GIBDO + 1)
    assert w1(0x7594 + GIBDO + 2) == GF + 1, "one gibdo frame"
    PAL0 = w1(PALT + GF)
    LF, LN = w1(0x7594 + LIKELIKE + 1), w1(0x7594 + LIKELIKE + 2) - w1(0x7594 + LIKELIKE + 1)
    LPAL = w1(PALT + LF)
    assert all(w1(PALT + LF + k) == LPAL for k in range(LN)), "like like frames: one palette"
    UPG = 0x066B                                        # the blue like likes upgrade: UPGRADES $80
    KF, ZF = w1(0x7594 + KEESE + 1), w1(0x7594 + ZOL + 1)
    assert w1(0x7594 + KEESE + 2) == KF + 2 and w1(0x7594 + ZOL + 2) == ZF + 2, "two frames each"
    KPAL, ZPAL = w1(PALT + KF), w1(PALT + ZF)
    assert w1(PALT + KF + 1) == KPAL and w1(PALT + ZF + 1) == ZPAL
    KLV, ZLV = lol_fixed.LV["keese"], lol_fixed.LV["zol"]
    ZFULL = lol_fixed.hp(ZOL, 0x40)                     # a leveled Zol's 4 health, a split's 2 (at most the 4)
    ZHALF = min(0x20, ZFULL)

    def build_kz(org):
        k = Asm(org)
        k.label("kz").abs(0xBD, 0x034F).b(0xC9, KEESE).br(0xF0, "g_kj").b(0xC9, KEESE2).br(0xF0, "g_kj")
        k.b(0xC9, ZOL).br(0xF0, "g_zj").b(0xC9, GEL).br(0xF0, "g_4j").b(0xC9, GEL2).br(0xF0, "g_5j")
        k.b(0xC9, 0x60).br(0xF0, "g_6j").b(0xC9, 0x00).br(0xF0, "g_6j")   # (a keese dies straight to an empty slot)
        k.label("kz_nj").b(0xA9, 0x00).abs(0x9D, MARK)
        k.label("kz_o").b(0x60)
        k.label("g_kj").abs(0x4C, "g_k")
        k.label("g_zj").abs(0x4C, "g_z")
        k.label("g_4j").abs(0x4C, "g_4")
        k.label("g_5j").abs(0x4C, "g_5")
        k.label("g_6j").abs(0x4C, "g_60")
        k.label("z_nj").b(0xA9, 0x00).abs(0x9D, MARK).b(0x60)
        # (owner 2026-12-01) a leveled Keese just killed (the death code leaves its type in $0412; the slot empty, or
        # a death puff, $60): XP_KEESE less the containers (lol_build's table gives a keese's 4, nothing at these
        # levels); $0412 then a gel's (no drops either), so once
        k.label("g_60").abs(0xBD, 0x0412).b(0xC9, KEESE).br(0xF0, "x6_k").b(0xC9, KEESE2).br(0xD0, "z_60")
        k.label("x6_k").abs(0xAD, HVE).b(0xC9, KLV).br(0x90, "z_nj").b(0xA9, GEL).abs(0x9D, 0x0412)
        k.abs(0xAD, 0x066F).b(0x4A, 0x4A, 0x4A, 0x4A, 0x18, 0x69, 0x01, 0x85, 0x02)
        k.b(0xA9, XP_KEESE, 0x38, 0xE5, 0x02).br(0x90, "z_nj").b(0x18).abs(0x6D, 0x0677).abs(0x8D, 0x0677)
        k.br(0x90, "z_nj").b(0xA9, 0xFF).abs(0x8D, 0x0677).br(0xD0, "z_nj")
        # (owner 2026-12-01) a leveled Keese: each kill in the room (RoomKillCount $034F, at most KEESE_CAP) adds a
        # quarter of its own speed (its flight's $041F, the fraction it moves by) as extra steps: MARK the fraction
        k.label("g_k").abs(0xAD, HVE).b(0xC9, KLV).br(0x90, "z_nj").abs(0xAD, 0x034F).br(0xF0, "k_o")
        k.b(0xC9, KEESE_CAP).br(0x90, "k_c").b(0xA9, KEESE_CAP)
        k.label("k_c").b(0x85, 0x02).abs(0xBD, 0x041F).b(0x29, 0xE0, 0x4A, 0x4A, 0x85, 0x03).br(0xF0, "k_o")
        k.label("k_lp").abs(0xBD, MARK).b(0x18, 0x65, 0x03).abs(0x9D, MARK).br(0x90, "k_nx")
        k.b(0xB5, 0x98, 0x4A).br(0x90, "k_1").b(0xF6, 0x70)
        k.label("k_1").b(0x4A).br(0x90, "k_2").b(0xD6, 0x70)
        k.label("k_2").b(0x4A).br(0x90, "k_3").b(0xF6, 0x84)
        k.label("k_3").b(0x4A).br(0x90, "k_nx").b(0xD6, 0x84)
        k.label("k_nx").b(0xC6, 0x02).br(0xD0, "k_lp")
        k.label("k_o").abs(0x4C, "kz_o")
        # (owner 2026-12-01) a Zol a Gel became dies (its death puff, $60; $0412 its type; MARK $A8 or $B0-$BF):
        # it doesn't count toward the room's kills (RoomKillCount $034F, the death code's), as split Zols never do
        k.label("z_60").b(0xC9, ZOL).br(0xD0, "z_nj3").abs(0xBD, MARK).b(0xC9, 0xA8).br(0xF0, "z_dk")
        k.b(0xC9, 0xB0).br(0x90, "z_nj3")
        k.label("z_dk").abs(0xAD, 0x034F).br(0xF0, "z_nj3").abs(0xCE, 0x034F).br(0xB0, "z_nj3")
        k.label("z_nj3").b(0xA9, 0x00).abs(0x9D, MARK).b(0x60)
        # a leveled Zol: 4 health the first frame the game has set its own ($A6: done); one a Gel became ($B0-$BE:
        # counting) gains 1 every ZOL_REGEN frames up to 4
        k.label("z_o").abs(0x4C, "kz_o")
        k.label("g_z").abs(0xAD, HVE).b(0xC9, ZLV).br(0x90, "z_nj2").abs(0xBD, MARK).b(0xC9, 0xA6).br(0xF0, "z_o")
        k.b(0xC9, 0xA8).br(0xF0, "z_o")                                         # ($A8: one a Gel became, healed)
        k.b(0xC9, 0xB0).br(0xB0, "z_rg").abs(0xBD, 0x0485).br(0xF0, "z_o")
        k.b(0xA9, ZFULL).abs(0x9D, 0x0485).b(0xA9, 0xA6).abs(0x9D, MARK).br(0xD0, "z_o")
        k.label("z_full").b(0xA9, ZFULL).abs(0x9D, 0x0485).b(0xA9, 0xA8).abs(0x9D, MARK).br(0xD0, "z_o")
        k.label("z_rg").abs(0xFE, MARK).abs(0xBD, MARK).b(0xC9, 0xB0 + ZOL_REGEN).br(0x90, "z_o")
        k.b(0xA9, 0xB0).abs(0x9D, MARK).abs(0xBD, 0x0485).b(0x18, 0x69, 0x10).abs(0x9D, 0x0485)
        k.b(0xC9, ZFULL).br(0xB0, "z_full").br(0x90, "z_o")
        # a leveled Gel from a split: 2 health (the frame after it appears), then GEL_TIME frames on it becomes a
        # Zol with 2 health, regaining the rest (MARK 1 - GEL_TIME: its count)
        k.label("z_nj2").abs(0x4C, "kz_nj")
        k.label("z_o2").abs(0x4C, "kz_o")
        k.label("g_4").abs(0xAD, HVE).b(0xC9, ZLV).br(0x90, "z_nj2").abs(0xBD, MARK).br(0xF0, "g4_n")
        k.b(0xC9, GEL_N + 1).br(0xB0, "g4_n").b(0xC9, 0x01).br(0xD0, "g4_c").b(0xA9, ZHALF).abs(0x9D, 0x0485)
        k.label("g4_c")
        if _LFX.FIXED:
            k.b(0xA5, 0x15, 0x4A).br(0xB0, "z_o2")                              # (odd frames: no count)
        k.abs(0xFE, MARK).abs(0xBD, MARK).b(0xC9, GEL_N + 1).br(0x90, "z_o2")
        k.b(0xA9, ZOL).abs(0x9D, 0x034F).b(0xA9, ZHALF).abs(0x9D, 0x0485).b(0xA9, 0xB0).abs(0x9D, MARK)
        if _LFX.FIXED:      # (2026-12-01) and a Zol's drawing ($04BF: the type's attribute, $FAEF; a Gel's is 8 px wide
            k.abs(0xAD, 0xFAEF + ZOL).abs(0x9D, 0x04BF)                       #  in its own colors: half a green Zol)
        k.b(0xA9, 0x00, 0x95, 0xAC)                                             # (a Zol's state: 0, walking; 2 splits)
        k.br(0xF0, "z_o2")
        k.label("g4_n").b(0xA9, 0x01).abs(0x9D, MARK).br(0xD0, "z_o2")
        # a room's own leveled Gel: 2 health, the frame after it is first seen ($A7, then $A6)
        k.label("g_5").abs(0xAD, HVE).b(0xC9, ZLV).br(0x90, "z_nj2").abs(0xBD, MARK).b(0xC9, 0xA6).br(0xF0, "z_o2")
        k.b(0xC9, 0xA7).br(0xF0, "g5_s").b(0xA9, 0xA7).abs(0x9D, MARK).br(0xD0, "z_o2")
        k.label("g5_s").b(0xA9, ZHALF).abs(0x9D, 0x0485).b(0xA9, 0xA6).abs(0x9D, MARK).br(0xD0, "z_o2")
        return k
    import lol_ganon2                   # (bank 11's top, with Ganon's hard fight: banks 3 and 6 are full)
    KZ = lol_ganon2.reserve(build_kz).labels["kz"]
    import lol_v3core as V
    import lol_ganon2                   # (owner 2026-12-01: Ganon's hard fight's tiles, every frame)
    CS = lol_ganon2.csync(rom)

    def build(org):
        a = Asm(org)
        a.label("gfr").b(0x8A, 0x48, 0x98, 0x48).b(*V.far(3, CS)).abs(0xAD, JSLOT).br(0xF0, "j_p")   # (X, Y kept)
        a.br(0x10, "j_g").b(0x29, 0x7F, 0xAA, 0xA9, 0x28).abs(0x9D, 0x0412)          # a Sword-Eater: the Rope's drops
        a.b(0xA9, 0x00).abs(0x9D, MARK).abs(0x8D, JSLOT).br(0xF0, "j_p")
        a.label("j_g").b(0xAA).b(0xA9, 0x30).abs(0x9D, 0x0412)                         # a Jewelry Breaker: a gibdo's
        a.b(0xA9, 0x00).abs(0x8D, JSLOT).abs(0xAD, 0x0662).b(0xC9, 0x02).br(0xD0, "j_p")
        a.b(0xA9, 0x01).abs(0x8D, 0x0662).b(0xA8).abs(0xB9, 0x7325).b(0x48).b(0xA6, 0x16).abs(0xBC, 0xEA0E)
        a.b(0x68).abs(0x99, 0x6804).abs(0x8D, 0x6B92).b(0x85, 0x00)
        a.abs(0xAC, 0x0301)                                                # ($3F11 in the tile buffer, as lol_hshrine)
        a.b(0xA9, 0x3F).abs(0x99, 0x0302).b(0xA9, 0x11).abs(0x99, 0x0303).b(0xA9, 0x01).abs(0x99, 0x0304)
        a.b(0xA5, 0x00).abs(0x99, 0x0305).b(0xA9, 0xFF).abs(0x99, 0x0306)
        a.b(0x98, 0x18, 0x69, 0x04).abs(0x8D, 0x0301)
        # Jewelry Breakers' palette ($00: 3 or the gibdo's own; FAR keeps $00 / $01)
        a.label("j_p").b(0xA0, PAL0 & 3).b(0xA5, 0x10).br(0xF0, "j_s").abs(0xAD, HVE).b(0xC9, lol_fixed.LV["gibdo"])
        a.br(0x90, "j_s").abs(0xAD, 0x0662).b(0xC9, 0x02).br(0xD0, "j_s")
        if _HS.ACTIVE:
            a.abs(0xAD, _HS.A8_FLAG).b(0x29, 0x10).br(0xD0, "j_s")
        a.b(0xA0, 0x03)
        a.label("j_s").b(0x84, 0x00, 0x98).b(0x09, PAL0 & 0xFC).abs(0x8D, PALT + GF)
        # Sword-Eaters' palette ($01: 3 or the like like's own)
        a.b(0xA0, LPAL & 3).b(0xA5, 0x10).br(0xF0, "s_s").abs(0xAD, 0x0657).b(0xC9, 0x03).br(0xD0, "s_s")
        a.abs(0xAD, UPG).br(0x30, "s_s").b(0xA0, 0x03)
        a.label("s_s").b(0x84, 0x01, 0xA2, LN - 1)
        a.label("s_pl").b(0x98, 0x09, LPAL & 0xFC).abs(0x9D, PALT + LF).b(0xCA).br(0x10, "s_pl")
        # (owner 2026-12-01) leveled Keese: the blue keese's frames in palette 3 (the level's); leveled Zols red (2)
        a.b(0xA0, KPAL & 3).b(0xA5, 0x10).br(0xF0, "k_s").abs(0xAD, HVE).b(0xC9, KLV).br(0x90, "k_s").b(0xA0, 0x03)
        a.label("k_s").b(0x98, 0x09, KPAL & 0xFC).abs(0x8D, PALT + KF).abs(0x8D, PALT + KF + 1)
        a.b(0xA0, ZPAL & 3).b(0xA5, 0x10).br(0xF0, "z_s").abs(0xAD, HVE).b(0xC9, ZLV).br(0x90, "z_s").b(0xA0, 0x02)
        a.label("z_s").b(0x98, 0x09, ZPAL & 0xFC).abs(0x8D, PALT + ZF).abs(0x8D, PALT + ZF + 1)
        # a new room: the like likes' marks cleared
        a.b(0xA5, 0xEB).abs(0xCD, LASTROOM).br(0xF0, "g_0").abs(0x8D, LASTROOM).b(0xA9, 0x00, 0xA2, 0x0B)
        a.label("m_cl").abs(0x9D, MARK).b(0xCA).br(0xD0, "m_cl").abs(0x8D, PRIME)
        a.label("g_0").b(0xA5, 0x10).br(0xD0, "g_1").abs(0x4C, "g_x")
        a.label("g_1").b(0xA2, 0x01)
        a.label("g_l").abs(0xBD, 0x034F).b(0xC9, GIBDO).br(0xF0, "g_gb").b(0xC9, LIKELIKE).br(0xF0, "g_ll")
        a.b(0xC9, 0x60).br(0xD0, "g_kz").abs(0xBD, MARK).b(0xC9, 0xA5).br(0xF0, "g_xp")
        # (owner 2026-12-01) the rest - leveled Keese, Zols and Gels, a keese's death, other kinds' marks - in bank 6
        a.label("g_kz").b(*V.far(lol_ganon2.HBANK, KZ)).abs(0x4C, "g_n")
        a.label("g_nj").b(0xA9, 0x00).abs(0x9D, MARK).abs(0x4C, "g_n")           # (another kind: its mark cleared)
        a.label("g_xp")
        # a Sword-Eater that died of its wounds: 14 XP, the like like's 8 given already (each less the containers)
        a.b(0xA9, 0x00).abs(0x9D, MARK).abs(0xAD, 0x066F).b(0x4A, 0x4A, 0x4A, 0x4A, 0x18, 0x69, 0x01, 0x85, 0x02)
        a.b(0xA9, XP_SE).b(0x38, 0xE5, 0x02).br(0xB0, "x_1").b(0xA9, 0x00)
        a.label("x_1").b(0x85, 0x03, 0xA9, XP_LL).b(0x38, 0xE5, 0x02).br(0xB0, "x_2").b(0xA9, 0x00)
        a.label("x_2").b(0x85, 0x02, 0xA5, 0x03, 0x38, 0xE5, 0x02, 0x18).abs(0x6D, 0x0677).abs(0x8D, 0x0677)
        a.abs(0x4C, "g_n")
        # an orange gibdo (leveled): its palette bit, then the rush
        a.label("g_gb").abs(0xAD, HVE).b(0xC9, lol_fixed.LV["gibdo"]).br(0x90, "g_nj")
        a.abs(0xBD, 0x04BF).b(0x09, 0x08).b(0xA4, 0x00, 0xC0, 0x03).br(0xD0, "g_bit").b(0x29, 0xF7)
        a.label("g_bit").abs(0x9D, 0x04BF).b(0xA9, GIBDO_SPEED, 0x85, 0x02, 0xA9, RUSH_SPEED, 0x85, 0x03)
        a.abs(0x4C, "rush")
        # a like like: a Sword-Eater ($01 = 3) the first time seen in the room: 15 health; then the rush
        a.label("g_ll").b(0xA5, 0x01, 0xC9, 0x03).br(0xD0, "g_nj").abs(0xBD, MARK).b(0xC9, 0xA5).br(0xF0, "g_lr")
        a.abs(0xBD, 0x0485).br(0xF0, "g_lr")                                    # (not set up by the game yet)
        a.b(0xA9, 0xA5).abs(0x9D, MARK).b(0xA9, lol_fixed.hp(LIKELIKE, SE_HP)).abs(0x9D, 0x0485)
        a.label("g_lr").abs(0xBD, 0x042C).br(0xD0, "g_n")                       # (holding Link: no rush)
        a.b(0xA9, LL_SPEED, 0x85, 0x02, 0xA9, LL_RUSH, 0x85, 0x03)
        # the rush ($02 its speed, $03 the rush's)
        a.label("rush").abs(0xBD, 0x03BC).b(0xC5, 0x03).br(0xD0, "g_w")
        a.b(0xB5, 0x98).abs(0xDD, RUSH_DIR).br(0xF0, "g_n")                     # rushing: still its way
        a.b(0xA5, 0x02).abs(0x9D, 0x03BC).br(0xD0, "g_n")                       # turned: the rush ends
        a.label("g_w").b(0xA5, 0x70, 0x38, 0xF5, 0x70).br(0xB0, "g_ax").b(0x49, 0xFF, 0x69, 0x01)
        a.label("g_ax").b(0xC9, 0x08).br(0xB0, "g_h")
        a.b(0xA0, 0x08, 0xA5, 0x84, 0xD5, 0x84).br(0x90, "g_go").b(0xA0, 0x04).br(0xD0, "g_go")   # up / down
        a.label("g_h").b(0xA5, 0x84, 0x38, 0xF5, 0x84).br(0xB0, "g_ay").b(0x49, 0xFF, 0x69, 0x01)
        a.label("g_ay").b(0xC9, 0x08).br(0xB0, "g_n")
        a.b(0xA0, 0x02, 0xA5, 0x70, 0xD5, 0x70).br(0x90, "g_go").b(0xA0, 0x01)                    # left / right
        a.label("g_go").b(0x94, 0x98, 0x98).abs(0x9D, RUSH_DIR).b(0xA5, 0x03).abs(0x9D, 0x03BC)
        a.label("g_n").b(0xE8, 0xE0, 0x0C).br(0xF0, "g_x").abs(0x4C, "g_l")
        a.label("g_x").b(0x68, 0xA8, 0x68, 0xAA, 0x60)
        return a
    import lol_v3core as V                       # (bank 0, beside the frame hook: a plain JSR)
    L = dict(V.put0(rom, build).labels)
    L["_bank"] = 0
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
