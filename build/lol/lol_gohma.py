"""Legend of Link: the Hydra Gohma (owner, 2026-11-25): any Gohma ($33 / $34) at 14+ heart containers (as enemies
see them: HVE $D0) that the room puts in slot 1 (a boss room's).

  - purple (sprite palette 3 sent as COLORS), with two of Gleeok's heads on necks from the north wall; the heads
    sway, bite and spit fireballs as Gleeok's; Gohma spits its own as before;
  - a head cut off flies about as Gleeok's do; while any head is on, Gohma's eye stays shut, and once both are gone
    it opens for good (arrows from below, as ever), with the blue Gohma's health.

How: at the Gohma's init (slot 1) the slot becomes a two-headed Gleeok ($43: its init runs instead; Gleeok's code
owns slots 1-6 and puts cut heads in 7-8), and the Gohma is made in slot GS (11: none of the fields Gleeok borrows),
with its own init. HYB (stack page) says so; a slot 1 init clears it first, unless its Gohma still lives in that
room (the cut-off Gleeok's own slot 1 init). Each frame:
  Gleeok's update (lol_gleeok's JSR at $A4DE) -> with HYB: no body drawn, no red Gleeok; the two necks' roots
      (their first segment, in Gleeok's WRAM neck tables) set on the north wall
  UpdateObject's $33 / $34 -> with HYB, slot GS: the eye's timer held shut ($78) while a Gleeok is in slot 1, else
      open ($40), then $A316
  Gohma's palette ($A419: type - $32) -> 3 for it"""
from lol_af import Asm, place, patch, BANK

HVE = 0x016F
import lol_fixed as _LF0
AT = _LF0.lvl("gohma", 0xD0)
HYB = 0x0160                    # 0 no, 1 made (its Gohma to come), 2 on
KIND = 0x0161                   # the Gohma's type
HROOM = 0x016D                  # (stack page, unused) the room it was made in
GS = 0x0B
GLEEOK = 0x43
HP = 0x60                       # the blue Gohma's ($33)
COLORS = (0x04, 0x14, 0x30)                  # (owner: purple; green vanished in green levels)
NECK_X, NECK_Y = (0x0438, 0x0452), (0x0445, 0x045F)     # Gleeok's neck tables (bank 4 $A4C6...): x, y; segment 0
ROOT_X, ROOT_Y = (0x4C, 0xA4), 0x40                      # the roots: the north wall, halfway from the middle to
                                                         #  each side (owner 2026-11-25: less flicker; 11-26: up to the
                                                         #  play area's top edge, $40: above it is the status bar)
GOHMA_INIT = 0xA161
SOUTH_EXTRA = 0x60              # ($80 + $60 = $E0 of $100 a frame = $38 of $40: blue darknut $28 + 2 x $08)
TOP_Y, BOT_Y = 0x90, 0xB0      # (its own band is $70-$90: two squares lower)


def apply(rom: bytearray, notes: list) -> None:
    import lol_wizzrobe as W
    import lol_v3core as V
    from lol_newups import free_in
    b4 = BANK(4) - 0x8000
    b7 = BANK(7) - 0xC000
    assert rom[b4 + 0xA4C6:b4 + 0xA4C8] == bytes([0x38, 0x52]) and rom[b4 + 0xA4CE:b4 + 0xA4D0] == bytes([0x45, 0x5F])
    ATTR = lambda t: rom[b7 + 0xFAEF + t]

    def code(o):
        a = Asm(o)
        # init (X the slot, A / [00] the type), the init chain's end
        # (owner 2026-11-25: not while its Gohma lives in slot GS - a cut-off Gleeok's slot 1 init came after the heads
        #  and turned it back into a plain Gohma; a new room's init finds slot GS empty)
        a.label("init").b(0xE0, 0x01).br(0xD0, "i_g").b(0xA8).abs(0xAD, 0x034F + GS).b(0xC9, 0x33).br(0xF0, "i_k")
        a.b(0xC9, 0x34).br(0xD0, "i_c")
        a.b(0xA5, 0xEB).abs(0xCD, HROOM).br(0xF0, "i_k")                          # (the same room: kept)
        a.label("i_c").b(0xA9, 0x00).abs(0x8D, HYB)
        a.label("i_k").b(0x98)
        a.label("i_g").b(0xC9, 0x33).br(0xF0, "i_go").b(0xC9, 0x34).br(0xF0, "i_go")
        a.label("i_nx").b(0x60, 0xEA, 0xEA)                                # (lol_patra: JMP its init)
        a.label("i_go").b(0xE0, 0x01).br(0xD0, "i_r").abs(0xAD, HVE).b(0xC9, AT).br(0x90, "i_r")
        a.b(0xA5, 0x00).abs(0x8D, KIND).b(0xA9, 0x01).abs(0x8D, HYB).b(0xA5, 0xEB).abs(0x8D, HROOM)               # (its Gohma: Gleeok's first frame)
        # this slot: a two-headed Gleeok (InitObject goes on with [00])
        a.b(0xA9, GLEEOK, 0x85, 0x00).abs(0x9D, 0x034F).b(0xA9, ATTR(GLEEOK)).abs(0x9D, 0x04BF)
        # sprite palette 3: purple (the transfer buffer)
        a.b(0x8A, 0x48).abs(0xAE, 0x0301)
        a.b(0xA9, 0x3F).abs(0x9D, 0x0302).b(0xA9, 0x1D).abs(0x9D, 0x0303).b(0xA9, 0x03).abs(0x9D, 0x0304)
        for k, c in enumerate(COLORS):
            a.b(0xA9, c).abs(0x9D, 0x0305 + k)
        a.b(0xA9, 0xFF).abs(0x9D, 0x0308).b(0x8A, 0x18, 0x69, 0x06).abs(0x8D, 0x0301).b(0x68, 0xAA)
        a.label("i_r").b(0x60)
        return a
    def gl(o):
        a = Asm(o)
        # Gleeok's frame with HYB: no red Gleeok's flames; the necks' roots to Gohma's sides
        a.label("frame").b(0xA9, 0x00).abs(0x8D, 0x015F)                    # (lol_gleeok's PEND)
        a.abs(0xAD, 0x034F + GS).b(0xC9, 0x33).br(0xF0, "f_ok").b(0xC9, 0x34).br(0xD0, "f_r")
        a.label("f_ok")
        for n in range(2):                                                 # (owner: on the north wall)
            a.b(0xA9, ROOT_X[n]).abs(0x8D, NECK_X[n]).b(0xA9, ROOT_Y).abs(0x8D, NECK_Y[n])
        a.label("f_r").b(0x60)
        # the Gohma, in slot GS (Gleeok's first frame: the room's own objects are made by now); its init follows
        a.label("prep").abs(0xAD, KIND).abs(0x8D, 0x034F + GS).b(0xC9, 0x33).br(0xD0, "p_4").b(0xA9, ATTR(0x33))
        a.br(0xD0, "p_a")
        a.label("p_4").b(0xA9, ATTR(0x34))
        a.label("p_a").abs(0x8D, 0x04BF + GS)
        a.b(0xA9, 0x00).abs(0x8D, 0x0405 + GS).b(0xA9, GS, 0x85, 0x28 + GS).b(0xA9, 0x02).abs(0x8D, HYB).b(0x60)
        a.label("hp").b(0xA9, HP).abs(0x8D, 0x0485 + GS).b(0x60)
        # Gohma's frame (X): with HYB in slot GS, the eye shut while a Gleeok is in slot 1, else open for good
        a.label("eye").abs(0xAD, HYB).br(0xF0, "e_r").b(0xE0, GS).br(0xD0, "e_r")
        # (owner 2026-11-25) its band two squares lower (TOP_Y-BOT_Y): at the top up turns down, at the bottom down up
        a.b(0xB5, 0x84, 0xC9, TOP_Y).br(0xB0, "e_t").b(0xA9, TOP_Y, 0x95, 0x84, 0xA9, 0x04, 0x95, 0x98).br(0xD0, "e_u")
        a.label("e_t").b(0xC9, BOT_Y + 1).br(0x90, "e_u").b(0xA9, BOT_Y, 0x95, 0x84, 0xA9, 0x08, 0x95, 0x98)
        a.label("e_u")
        # (owner 2026-11-25) south at the blue darknut's speed + 2 steps ($38 of $40 a pixel: 7/8 px a frame); its
        # own is $80 of $100 a frame in $041F, so $60 more going south (back up and sideways: its own)
        a.b(0xB5, 0x98, 0xC9, 0x04).br(0xD0, "e_v").abs(0xBD, 0x041F).b(0x18, 0x69, SOUTH_EXTRA).abs(0x9D, 0x041F)
        a.br(0x90, "e_v").b(0xF6, 0x84)
        a.label("e_v")
        a.abs(0xAD, 0x0350).b(0x38, 0xE9, 0x42, 0xC9, 0x04, 0xA9, 0x40).br(0xB0, "e_s")
        a.b(0xA9, HP).abs(0x9D, 0x0485).b(0xA9, 0x78)                      # (heads on: the health held at HP)
        a.label("e_s").abs(0x9D, 0x0444)
        a.label("e_r").b(0x60)
        return a

    n = len(code(0x8000).bytes())
    at = free_in(rom, 2, n, 0xB940)
    c = code(at)
    place(rom, 2, at, c.bytes())
    INIT = c.labels["init"]
    global LABELS
    LABELS = c.labels
    n2 = len(gl(0x8000).bytes())
    at2 = free_in(rom, 2, n2, 0xB940)
    g = gl(at2)
    place(rom, 2, at2, g.bytes())

    # the init chain: lol_wizzrobe's i_nx
    nx = BANK(2) + W.LABELS["i_nx"] - 0x8000
    assert rom[nx:nx + 3] == bytes([0x60, 0xEA, 0xEA])
    rom[nx:nx + 3] = bytes([0x4C, INIT & 0xFF, INIT >> 8])

    # bank 4: Gleeok's update (lol_gleeok's JSR at $A4DE), Gohma's update entry, Gohma's palette ($A419: 9 bytes)
    old_gl = rom[b4 + 0xA4DF] | rom[b4 + 0xA4E0] << 8                     # (lol_gleeok's entry)
    assert rom[b4 + 0xA4DE] == 0x20

    def stubs(o):
        s = Asm(o)
        s.label("gl").b(*V.far(2, X["glx"])).b(0x60)
        s.label("go").b(*V.far(2, g.labels["eye"])).abs(0x4C, 0xA316)
        return s

    def glx(o):
        a = Asm(o)
        # (bank 2) Gleeok's update entry: without HYB lol_gleeok's own; with it, the Gohma first, then the necks
        a.label("glx").abs(0xAD, HYB).br(0xD0, "x_h").b(*V.far(4, old_gl)).b(0x60)
        a.label("x_h").b(0xC9, 0x01).br(0xD0, "x_f").abs(0x20, g.labels["prep"])
        a.b(0x8A, 0x48, 0xA2, GS).b(*V.far(4, GOHMA_INIT)).b(0x68, 0xAA).abs(0x20, g.labels["hp"])
        a.label("x_f").abs(0x4C, g.labels["frame"])
        # Gohma's palette (X): 3 for it, else type - $32 (as $A419)
        a.label("palx").abs(0xAD, HYB).br(0xF0, "p_o").b(0xE0, GS).br(0xD0, "p_o").b(0xA9, 0x03).abs(0x4C, 0x7988)
        a.label("p_o").abs(0xBD, 0x034F).b(0x38, 0xE9, 0x32).abs(0x4C, 0x7988)
        return a
    nx2 = len(glx(0x8000).bytes())
    ax = free_in(rom, 2, nx2, 0xB940)
    xg = glx(ax)
    place(rom, 2, ax, xg.bytes())
    X = xg.labels
    n4 = len(stubs(0xB000).bytes())
    s4 = free_in(rom, 4, n4, 0xB000, 0xBE00)                              # (not $BE00+: lol_zombie's)
    s = stubs(s4)
    place(rom, 4, s4, s.bytes())
    rom[b4 + 0xA4DE:b4 + 0xA4E1] = bytes([0x20, s.labels["gl"] & 0xFF, s.labels["gl"] >> 8])
    patch(rom, 4, 0xA419, bytes.fromhex("bd4f0338e9324c8879"), V.far(2, X["palx"]) + bytes([0x60, 0xEA]))
    for t in (0x33, 0x34):
        ut = b4 + V.TABLES4 + 3 + 2 * t
        assert rom[ut:ut + 2] == bytes([0x16, 0xA3]), rom[ut:ut + 2].hex()
        rom[ut:ut + 2] = bytes([s.labels["go"] & 0xFF, s.labels["go"] >> 8])
    # (owner 2026-11-25: it lagged in a room of four shooting statues) the statues hold their fire while it's on:
    # UpdateStatues' LDY #2 / LDA PersonFireballsEnabled (bank 4 $8650) -> JSR st: HYB -> leave UpdateStatues
    # (owner 2026-11-29, seeded) and while a blue triple dodongo ($31 at 10+ containers, lol_dodongo) is in the room:
    # the test in bank 2 (bank 4 is nearly full), carry set: hold fire
    import lol_fixed, lol_dodongo
    if lol_fixed.FIXED:
        def dk(o):
            q = Asm(o)
            q.abs(0xAD, HYB).br(0xD0, "d_y").abs(0xAD, HVE).b(0xC9, lol_dodongo.HC_AT).br(0x90, "d_r")
            q.b(0xA2, 0x0B).label("d_l").abs(0xBD, 0x034F).b(0xC9, 0x31).br(0xF0, "d_y").b(0xCA).br(0xD0, "d_l")
            q.b(0x18, 0x60).label("d_y").b(0x38).label("d_r").b(0x60)
            return q
        n_dk = len(dk(0x8000).bytes())
        a_dk = free_in(rom, 2, n_dk, 0xB300)
        place(rom, 2, a_dk, dk(a_dk).bytes())
    def st(o):
        q = Asm(o)
        if lol_fixed.FIXED:
            q.b(0x8A, 0x48).b(*V.far(2, a_dk)).b(0x68, 0xAA).br(0x90, "s_n").b(0x68, 0x68, 0x60)
        else:
            q.abs(0xAD, HYB).br(0xF0, "s_n").b(0x68, 0x68, 0x60)
        q.label("s_n").b(0xA0, 0x02).abs(0xAD, 0x04CC).b(0x60)
        return q
    n_st = len(st(0xB000).bytes())
    a_st = free_in(rom, 4, n_st, 0xB000, 0xBE00)
    place(rom, 4, a_st, st(a_st).bytes())
    patch(rom, 4, 0x8650, bytes.fromhex("a002adcc04"), bytes([0x20, a_st & 0xFF, a_st >> 8, 0xEA, 0xEA]))
    notes.append(f"Hydra Gohma at 14 containers (bank 2 ${at:04X} / ${at2:04X}, stubs bank 4 ${s4:04X})")
