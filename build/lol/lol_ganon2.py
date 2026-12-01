"""Legend of Link: Ganon's hard fight (owner 2026-12-01; seeded only).

When Link comes into Ganon's room with the magical sword ($0657 = 3) and the red ring ($0662 = 2, not the Heart
Ring), Ganon fights alone (no guards) and is drawn in one pose (the mirrored front one, pose 4: tiles $E0-$E7).
Each sword hit that doesn't turn him brown calls up a helper - a blue Lanmola, then the seed's big boss (Aquamentus
or a 3-headed Gleeok), then a blue Lanmola, and so on - and while it lives, and for HOLD frames after it dies,
Ganon can't be hit and doesn't hurt Link (his own fireballs still do). Helpers give no XP and drop nothing.

The tiles: csync (bank 3, every frame from lol_fixes' gfr) keeps the sprite tiles the room needs, one tile a frame
through the NMI's transfer buffer: in the hard fight the Lanmola's ($9E-$A1, enemy set B's first four) and the big
boss's ($C0-$D3 Aquamentus / $C0-$DD Gleeok, its flying head's eight at $A2-$A9: frames 198 / 199 pointed there);
anywhere else in Level 9 the level's own ($9E-$A9: its enemy set, through lol_genload's getter; $C0-$DD: Ganon's
set). Outside Level 9 nothing to do (a level's load sends its own).

RAM (stack page, below everything else's): HST $0105 (0 Ganon hittable, 1 a helper alive, 2 the hold), HTM $0106,
HCN $0107 (helpers called), HRM $0108 (the room the hard tiles are for; 0 none), CM $0109 (the list being sent:
0 the level's, 1 the hard fight's), CP $010A (its tiles sent)."""
from lol_af import Asm, BANK
import lol_fixed

HST, HTM, HCN, HRM, CM, CP = 0x0105, 0x0106, 0x0107, 0x0108, 0x0109, 0x010A
HOLD = 30
LANMOLA, AQUA, GLEEOK3, GLEEOK_HEAD = 0x3B, 0x3D, 0x44, 0x46
NOXP = 0x4E
SET_TAB, BOSS_TAB = 0x8000, 0x8014              # bank 3: the levels' enemy / boss pattern sets (2 bytes a level)
SET_B, BOSS_A, BOSS_B, BOSS_C = 0x9A9B, 0x9FDB, 0xA3DB, 0xA7DB   # (Lanmola's set; Aquamentus', Gleeok's, Ganon's)
GETTER = 0xABE0                                 # lol_genload's B3G "e": A = Level 9's enemy set * 2
HEAD_F = 198                                    # Gleeok's flying head's frames (198, 199: tiles $DE / $EE)


def gleeok():
    """The seed's big boss: True a 3-headed Gleeok, False Aquamentus."""
    import lol_v10 as V
    return V.rng("ganon's big boss").random() < 0.5


def lists():
    """Runs (dest tile, count, source address; None: Level 9's enemy set) for the level's tiles and the fight's."""
    normal = [(0x9E, 12, None), (0xC0, 30, BOSS_C)]
    if gleeok():
        hard = [(0x9E, 4, SET_B), (0xC0, 30, BOSS_B), (0xA2, 4, BOSS_B + 16 * 0x1E), (0xA6, 4, BOSS_B + 16 * 0x2E)]
    else:
        hard = [(0x9E, 4, SET_B), (0xC0, 20, BOSS_A)]
    return normal, hard


_C = {}


def csync(rom):
    """The tile keeper (bank 3); returns its address."""
    if "cs" in _C:
        return _C["cs"]
    from lol_newups import put3
    normal, hard = lists()
    gl = gleeok()
    HL = prepare()
    import lol_v3core as V
    data = []
    for d, n, src in normal:
        data += [d, n, (src or 0) & 0xFF, (src or 0) >> 8]
    data += [0]
    hard_at = len(data)
    for d, n, src in hard:
        data += [d, n, src & 0xFF, src >> 8]
    data += [0]

    def build(org, T=0x8000):
        a = Asm(org)
        a.label("cs").b(0xA5, 0x10, 0xC9, 0x09).br(0xF0, "c9")
        a.b(0xA9, 0x00).abs(0x8D, CM).abs(0x8D, HRM).b(0xA9, 0xFF).abs(0x8D, CP).b(0x60)   # (a level's load sends its own)
        # desired: the hard list in the room it was asked for
        a.label("c9").b(*V.far(HBANK, HL["hframe"], 3))                        # (the fight, every frame)
        a.b(0xA0, 0x00).abs(0xAD, HRM).br(0xF0, "c_d").b(0xC5, 0xEB).br(0xD0, "c_d").b(0xC8)
        a.label("c_d").b(0x98).abs(0xCD, CM).br(0xF0, "c_s").abs(0x8D, CM).b(0xA9, 0x00).abs(0x8D, CP)
        a.label("c_s")
        if gl:                          # (the flying head's frames: its tiles while the fight's are in)
            a.b(0xA9, 0xDE, 0xA0, 0xEE).abs(0xAE, CM).br(0xF0, "c_h").b(0xA9, 0xA2, 0xA0, 0xA6)
            a.label("c_h").abs(0x8D, 0x7613 + HEAD_F).abs(0x8C, 0x7613 + HEAD_F + 1)
        a.abs(0xAD, CP).b(0xC9, 0xFF).br(0xF0, "c_r")                      # (all sent)
        a.abs(0xAD, 0x0301).b(0xC9, 0x10).br(0xB0, "c_r")                   # (the buffer busy: next frame)
        # CP's run (Y: its row): $04 the offset in it
        a.abs(0xAD, CP).b(0x85, 0x04).b(0xA0, 0x00).abs(0xAD, CM).br(0xF0, "c_l").b(0xA0, hard_at)
        a.label("c_l").abs(0xB9, T).br(0xF0, "c_done")
        a.b(0xA5, 0x04).abs(0xD9, T + 1).br(0x90, "c_in")
        a.abs(0xF9, T + 1).b(0x85, 0x04, 0xC8, 0xC8, 0xC8, 0xC8).br(0xD0, "c_l")
        a.label("c_done").b(0xA9, 0xFF).abs(0x8D, CP)
        a.label("c_r").b(0x60)
        a.label("c_in").abs(0xB9, T).b(0x18, 0x65, 0x04, 0x85, 0x02)          # $02: the tile
        a.abs(0xB9, T + 2).b(0x85, 0x00).abs(0xB9, T + 3).b(0x85, 0x01).b(0x05, 0x00).br(0xD0, "c_src")
        a.abs(0x20, GETTER).b(0xAA).abs(0xBD, SET_TAB).b(0x85, 0x00).abs(0xBD, SET_TAB + 1).b(0x85, 0x01)
        a.label("c_src").b(0xA5, 0x04, 0x4A, 0x4A, 0x4A, 0x4A, 0x18, 0x65, 0x01, 0x85, 0x01)  # + offset * 16
        a.b(0xA5, 0x04, 0x0A, 0x0A, 0x0A, 0x0A, 0x18, 0x65, 0x00, 0x85, 0x00).br(0x90, "c_nc").b(0xE6, 0x01)
        a.label("c_nc")
        # the entry: PPU address (tile * 16), 16 bytes, $FF
        a.abs(0xAE, 0x0301).b(0xA5, 0x02, 0x4A, 0x4A, 0x4A, 0x4A).abs(0x9D, 0x0302)
        a.b(0xA5, 0x02, 0x0A, 0x0A, 0x0A, 0x0A).abs(0x9D, 0x0303).b(0xA9, 0x10).abs(0x9D, 0x0304)
        a.b(0xA0, 0x00)
        a.label("c_cp").b(0xB1, 0x00).abs(0x9D, 0x0305).b(0xE8, 0xC8, 0xC0, 0x10).br(0xD0, "c_cp")
        a.b(0xA9, 0xFF).abs(0x9D, 0x0305).b(0x8A, 0x18, 0x69, 0x03).abs(0x8D, 0x0301)
        a.abs(0xEE, CP).b(0x60)
        a.label("runs").b(*data)
        return a
    first = {}

    def b2(org):
        a = build(org)
        return build(org, a.labels["runs"])
    from lol_newups import put3_best
    a = put3_best(rom, b2, lo=0xB300)      # (not the big run at $ACA0: lol_heavy's)
    _C["cs"] = a.labels["cs"]
    return _C["cs"]


HBANK, AT, _PENDING = 11, None, None       # the fight's code: the top of data bank 11 (placed by late())
GHP, GCNT, GKILL, LEAVE = 0x010B, 0x010C, 0x010D, 32       # Ganon's health while away; the room's monster count; frames he stays
NODROP = 0x5D                               # (a type the death code doesn't count, with no XP and no drops)
GANON = 0x3E
PAL_NORMAL = (0x0F, 0x16, 0x2C, 0x3C)       # his sprite palette (3) as his own code sends it ($AF5C / $AF67)
_L = {}
# (vanilla, bank 7) the monsters' health ($FB4E: a nibble each) and sprite attributes ($FAEF)
HP = {LANMOLA: 0x20, AQUA: 0x60, GLEEOK3: 0xA0, GANON: 0xF0}
ATTR = {LANMOLA: 0x41, GANON: 0x81}


_RES = []


def reserve(build):
    """build(org) -> Asm, put at the top of bank 11 (below what is there already; placed by late()). The Asm."""
    global AT
    from lol_genload import TRAMPD
    top = AT if AT is not None else TRAMPD - 0x20
    n = len(build(0x8000).bytes())
    at = (top - n) & ~0x0F
    a = build(at)
    _RES.append((at, a.bytes()))
    AT = at
    return a


def prepare():
    """The fight's code built for the top of bank 11 (placed by late()); its labels (hard, hskip, hframe)."""
    if _L:
        return _L
    _L.update(reserve(_hard).labels)
    return _L


def late(rom):
    from lol_af import place
    for at, code in _RES:
        place(rom, HBANK, at, code)


def _hard(org):
    """(bank 11) hard: far from lol_ganon's code (X = Ganon's slot): carry set if this is the hard fight (the
    guards' code skipped), clear if not; a hit that doesn't turn him brown starts his leaving. hskip: far from bank
    4's stub in place of his JSR $AEE4: carry set while he can't be touched. hframe: every frame (csync): the helper
    in his place (slot 1, where the Lanmola and Gleeok must be), then Ganon back with his health."""
    import lol_hshrine as HS
    import lol_ganon as G
    MK, GROOM, SET_TYPE = G.MK, G.GROOM, G.SET_TYPE
    import lol_v3core as V
    a = Asm(org)
    boss = GLEEOK3 if gleeok() else AQUA
    a.label("hard").abs(0xAD, 0x0657).b(0xC9, 0x03).br(0xD0, "h_no").abs(0xAD, 0x0662).b(0xC9, 0x02).br(0xD0, "h_no")
    if HS.ACTIVE:
        a.abs(0xAD, HS.A8_FLAG).b(0x29, 0x10).br(0xD0, "h_no")
    a.b(0xA4, 0xEB).abs(0xB9, 0x69FE).br(0x30, "h_no")                     # (his own room: its monster $3E -
    a.abs(0xB9, 0x697E).b(0x29, 0x3F, 0xC9, GANON).br(0xD0, "h_no")         #  $697E's low bits, $69FE's bit 7 clear)
    a.b(0xA5, 0xEB).abs(0xCD, HRM).br(0xF0, "h_same").abs(0x8D, HRM)        # a new visit: all from the start
    a.b(0xA9, 0xF0).abs(0x8D, GHP)
    a.b(0xA9, 0x00).abs(0x8D, HST).abs(0x8D, HCN).b(0xA0, 0x0B)
    a.label("h_c0").abs(0x99, MK).b(0x88).br(0x10, "h_c0")
    a.label("h_same").b(0xA5, 0xEB).abs(0x8D, GROOM)                      # (lol_ganon's no-drop hook: this room)
    a.b(0xA9, 0x04).abs(0x9D, 0x046B)                                       # (one pose: tiles $E0-$E7)
    a.abs(0xAD, HST).br(0xD0, "h_ok").abs(0xAD, 0x0445).b(0xC9, 0x02).br(0xD0, "h_ok")   # (hittable, fighting)
    a.abs(0xBD, 0x042C).br(0xD0, "h_ok").b(0xB5, 0xAC).br(0xD0, "h_ok")
    a.abs(0xBD, 0x0485).abs(0xCD, GHP).abs(0x8D, GHP).br(0xB0, "h_ok")     # (GHP: his health last frame)
    a.b(0xA9, LEAVE).abs(0x8D, HTM).b(0xA9, 0x03).abs(0x8D, HST)           # lower: a hit; he leaves
    a.label("h_ok").b(0x38, 0x60)
    a.label("h_no").b(0x18, 0x60)
    a.label("hskip").b(0xA5, 0xEB).abs(0xCD, HRM).br(0xD0, "h_no").abs(0xAD, HST).br(0xF0, "h_no").b(0x38, 0x60)
    # ---- every frame ----
    a.label("hframe").abs(0xAD, HRM).br(0xF0, "f_r").b(0xC5, 0xEB).br(0xD0, "f_r")
    # helpers (their parts too): marked (no drops); a dying one becomes NODROP (no XP, not counted)
    a.b(0xA0, 0x0B)
    a.label("h_m").abs(0xB9, 0x034F).b(0xC9, LANMOLA).br(0xF0, "h_my").b(0xC9, boss).br(0xF0, "h_my")
    if boss == GLEEOK3:
        for t in (0x42, 0x43, 0x45, GLEEOK_HEAD):
            a.b(0xC9, t).br(0xF0, "h_my")
    a.br(0xD0, "h_mn")
    a.label("h_my").b(0xA9, 0x01).abs(0x99, MK).abs(0xB9, 0x0405).b(0x29, 0x10).br(0xF0, "h_mn")
    a.b(0xA9, NODROP).abs(0x99, 0x034F)
    a.label("h_mn").b(0x88).br(0xD0, "h_m")
    a.abs(0xAD, HST).b(0xC9, 0x03).br(0xF0, "f_lv").b(0xC9, 0x01).br(0xF0, "f_al").b(0xC9, 0x02).br(0xD0, "f_r")
    # the hold over: hittable again
    a.abs(0xCE, HTM).br(0xD0, "f_r").b(0xA9, 0x00).abs(0x8D, HST).abs(0xAD, GKILL).abs(0x8D, 0x034F)
    a.label("f_r").b(0x60)
    # leaving: after LEAVE frames he goes and the next helper takes slot 1
    a.label("f_lv").abs(0xCE, HTM).br(0xD0, "f_r")
    a.abs(0xAD, 0x034F).abs(0x8D, GKILL).abs(0xAD, 0x034E).abs(0x8D, GCNT).abs(0xAD, HCN).b(0x4A, 0xA9, LANMOLA)
    a.br(0x90, "f_t").b(0xA9, boss)                                         # (even: a Lanmola; odd: the big boss)
    a.label("f_t").abs(0x20, "sp").b(0xA9, 0x01).abs(0x8D, MK + 1).abs(0xEE, HCN).abs(0x8D, HST)
    a.abs(0xAE, 0x0340).b(0x60)                                             # (X: the game's current slot)
    # a helper out: any marked slot still holding something. (Aquamentus, once set up - it loads its own colors in
    # palette 3 - gets Ganon's back, once: HTM)
    a.label("f_al")
    if boss == AQUA:
        a.abs(0xAD, HTM).br(0xD0, "f_a0").abs(0xAD, 0x0350).b(0xC9, AQUA).br(0xD0, "f_a0")
        a.abs(0xAD, 0x0406).br(0xD0, "f_a0").abs(0xEE, HTM).abs(0x20, "f_pal")
        a.label("f_a0")
    a.b(0xA0, 0x0B)
    a.label("f_l").abs(0xB9, MK).br(0xF0, "f_n").abs(0xB9, 0x034F).br(0xD0, "f_r")
    a.label("f_n").b(0x88).br(0xD0, "f_l")
    # gone: Ganon back in slot 1 (his health, fighting, about to show himself elsewhere), untouchable for HOLD
    a.b(0xA9, GANON).abs(0x20, "sp")
    a.b(0xA9, 0x02).abs(0x8D, 0x0445).abs(0xAD, GHP).abs(0x9D, 0x0485)
    a.b(0xA9, 0x00, 0x95, 0xAC).abs(0x9D, 0x042C).abs(0x9D, 0x04F0).b(0xA9, 0x01, 0x95, 0x28)
    a.abs(0xAD, GCNT).abs(0x8D, 0x034E).abs(0xAD, GKILL).abs(0x8D, 0x034F)   # (the room's counts as they were)
    a.b(0xA9, 0x00, 0xA0, 0x0B)                                             # (the marks cleared)
    a.label("f_mc").abs(0x99, MK).b(0x88).br(0x10, "f_mc")
    a.b(0xA9, 0xF8, 0xA0, 0x00)                                             # (the helper's last sprites hidden:
    a.label("f_oam").b(0x99, 0x00, 0x02, 0xC8, 0xC8, 0xC8, 0xC8).br(0xD0, "f_oam")   #  nothing redraws them)
    a.abs(0x20, "f_pal")                                                    # his colors again
    a.b(0xA9, HOLD).abs(0x8D, HTM).b(0xA9, 0x02).abs(0x8D, HST).abs(0xAE, 0x0340).b(0x60)
    # sp: A = a type into slot 1. Aquamentus and Gleeok: as a called-up monster (smoke, then their own set-up);
    # the Lanmola: set up here (its own set-up, bank 4 $A8E4, makes slots 1-10 its segments; then where a room's
    # pair starts: along the bottom, heading right); Ganon: no set-up (his would freeze Link for his entrance)
    a.label("sp").b(0xA2, 0x01).b(0xC9, LANMOLA).br(0xF0, "sp_l").b(0xC9, GANON).br(0xF0, "sp_g")
    a.abs(0x4C, SET_TYPE)
    a.label("sp_l").abs(0x20, SET_TYPE).b(0xA9, 0x00).abs(0x9D, 0x0405).b(0xA9, HP[LANMOLA]).abs(0x9D, 0x0485)
    a.b(0xA9, ATTR[LANMOLA]).abs(0x9D, 0x04BF).b(*V.far(4, 0xA8E4, HBANK)).b(0xA0, 0x09)
    a.label("sp_ll").abs(0xB9, "lx").b(0x99, 0x71, 0x00).b(0xA9, 0xBD).b(0x99, 0x85, 0x00).b(0xA9, 0x01)
    a.b(0x99, 0x99, 0x00).b(0x88).br(0x10, "sp_ll").b(0xA2, 0x01, 0x60)
    a.label("lx").b(0xA4, 0xAC, 0xB4, 0xBC, 0xC2, 0x44, 0x4C, 0x54, 0x5C, 0x62)
    a.label("sp_g").abs(0x20, SET_TYPE).b(0xA9, 0x00).abs(0x9D, 0x0405).b(0xA9, 0xFA).abs(0x9D, 0x04B2)
    a.b(0xA9, ATTR[GANON]).abs(0x9D, 0x04BF).b(0xA9, 0x00).abs(0x9D, 0x0492).b(0x60)   # ($0492 $FF: set up)
    # f_pal: Ganon's colors into sprite palette 3 (the transfer buffer)
    a.label("f_pal").abs(0xAE, 0x0301)
    for k, v in enumerate((0x3F, 0x1C, 0x04) + PAL_NORMAL + (0xFF,)):
        a.b(0xA9, v).abs(0x9D, 0x0302 + k)
    a.b(0x8A, 0x18, 0x69, 0x07).abs(0x8D, 0x0301).b(0xA2, 0x01, 0x60)
    return a
