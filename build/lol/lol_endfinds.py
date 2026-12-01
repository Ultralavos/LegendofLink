"""Legend of Link: the end screen's finds (owner 2026-11-29; seeded games). Where Link found his items, a row each:
levels 1-9 and shrines A-D (page 1); the 4- and 8-triforce caves, "shops and other caves", the Armos, the coast
(page 2). Not shown: triforces, maps, compasses, minor drops (keys, bomb packs, pity hearts, rupees...). An upgrade
shows as UG.

What the game already keeps, read at the end:
  old men / prizes   lol_odds' saved bytes (STORE 0-8 levels 1-9, 11-14 shrines A-D): bit 7 and the item
  the item deck      each spot's entrance byte (lol_v10: $80 | the item, $FE the upgrade card): TAKE marks the spot's
                     item taken there as $C0 | the item taken (the deal reads its spots with $3F now)
New, written as an item is taken (TAKE, from lol_bombup's take, bank 0's af: far-called):
  level 9's two cellars          STORE 15 / 16 (shrines E / F's prize bytes: never used in seeded games)
  the 4- / 8-triforce caves      STORE 9 / 10 (the second quest's levels 4 / 6's old men: never used either)
  the coast ($5F) and the Armos  their deck spots (24, 25), as the levels' spots
Shops and other caves: what Link owns that no other row shows (keys, bomb packs and pity hearts aside; consumed items
are gone, a lower tier under a higher one isn't seen). Upgrades: those owned less the UG on the other rows.

COLLECT (the end screen's start, far-called) fills ROWS ($0400: 18 rows of 14 bytes: a count, then up to 13 item
codes; $FE an upgrade); lol_stats draws them."""
from lol_af import Asm, BANK, place

ROWS = 0x0400
NROWS, STRIDE, MAXN = 18, 14, 13
R_TRI4, R_TRI8, R_SHOPS, R_ARMOS, R_COAST = 13, 14, 15, 16, 17
UG = 0xFE
NITEMS = 0x2B                             # lol_stats' item pictures: codes 0-$2A; past them an upgrade's ware code
COAST_SCREEN = 0x5F
DROPS = (0x00, 0x0F, 0x18, 0x19, 0x1A, 0x21, 0x22, 0x23)   # bombs, rupees, keys, clock, heart container (a level-up's,
#                                                    2026-12-01), pity heart, fairy: never a find
S_L9, S_TRI = 15, 9                       # STORE: level 9's cellars (15, 16), the triforce caves (9, 10)
T = 0x01A3                                # (scratch: lol_upmix's / lol_enemies2's, idle at a take and the end)
T2, T3, T4 = 0x01A4, 0x01A5, 0x01A2
FAR_SHOW = None                           # lol_stats: the end screen's far call to COLLECT (patched by apply)
FAR_TAKE = None                           # lol_bombup: af's far call to TAKE


def _on():
    import lol_fixed, lol_entrances
    return lol_fixed.FIXED and lol_entrances.GEN


def sources():
    """(row, kind, address): kind 0 a saved byte (bit 7: the item, $7F), 1 a deck spot ($C0: taken, $3F)."""
    import lol_v10 as V10
    from lol_odds import STORE
    from lol_genload import HINT_QS
    slots = V10._C["slots"]
    out = []
    for lv in range(9):
        out.append((lv, 0, STORE + lv))
        if lv < 8:
            out += [(lv, 1, HINT_QS + slots[lv * 3 + y]) for y in range(3)]
    out += [(8, 0, STORE + S_L9), (8, 0, STORE + S_L9 + 1)]
    out += [(9 + k, 0, STORE + 11 + k) for k in range(4)]
    out += [(R_TRI4, 0, STORE + S_TRI), (R_TRI8, 0, STORE + S_TRI + 1)]
    out += [(R_ARMOS, 1, HINT_QS + slots[V10.ARMOS]), (R_COAST, 1, HINT_QS + slots[V10.COAST])]
    return out


# what Link owns: (address, value, item): byte == value (0: any but 0)
OWN_EQ = [(0x0657, 1, 0x01), (0x0657, 2, 0x02), (0x0657, 3, 0x03), (0x0659, 1, 0x08), (0x0659, 2, 0x09),
          (0x065A, 0, 0x0A), (0x065B, 1, 0x06), (0x065B, 2, 0x07), (0x065C, 0, 0x05), (0x065D, 0, 0x04),
          (0x065E, 1, 0x1F), (0x065E, 2, 0x20), (0x065E, 3, 0x20), (0x065E, 4, 0x20), (0x065F, 0, 0x10),
          (0x0660, 0, 0x0C), (0x0661, 1, 0x11), (0x0661, 2, 0x25), (0x0662, 1, 0x12), (0x0662, 2, 0x13),
          (0x0663, 0, 0x0D), (0x0664, 0, 0x0B), (0x0665, 0, 0x14), (0x0666, 0, 0x15), (0x0674, 0, 0x1D),
          (0x0675, 0, 0x1E), (0x0676, 0, 0x1C)]
BADGES = 0x0673
CARDS = ((0, 0x26), (2, 0x27), (4, 0x28))   # (shift, item): S, D, X (2 bits each)
MAX_BOMBS = 0x067C


def take_code(rom):
    """TAKE (A = the item being taken; A, X, Y kept)."""
    import lol_v10 as V10
    from lol_odds import STORE
    from lol_genload import HINT_QS, SUB_RM
    slots = V10._C["slots"]
    armos = V10.armos()[0][0]

    def build(org):
        a = Asm(org)
        a.label("take").abs(0x8D, T).abs(0x8D, T3).b(0x8A, 0x48, 0x98, 0x48)
        # (2026-12-01) the blue book handed over by a person: the caves take it as the red book ($11) with a red book
        # owned (lol_books), so with one owned the find is the blue book
        a.abs(0xAD, T).b(0xC9, 0x11).br(0xD0, "t_bk").abs(0xAD, 0x0661).br(0xF0, "t_bk").b(0xA9, 0x25).abs(0x8D, T)
        a.label("t_bk").abs(0xAD, T).b(0xA2, len(DROPS) - 1)
        a.label("t_d").abs(0xDD, "drops").br(0xF0, "t_o").b(0xCA).br(0x10, "t_d").br(0x30, "t_go")
        a.label("t_o").abs(0x4C, "t_out")
        a.label("t_go").abs(0xAD, T)
        a.b(0xC9, NITEMS).br(0x90, "t_c").b(0xA9, UG).abs(0x8D, T)                  # (an upgrade's code: UG)
        a.label("t_c").b(0xA5, 0x10).br(0xF0, "t_ow").abs(0xAE, 0x0678).br(0xD0, "t_o")   # (A-F: the shrines)
        a.b(0xC9, 0x09).br(0xF0, "t_l9").br(0xB0, "t_o")
        # levels 1-8: the spot whose room this is (SUB_RM 0-2): its entrance byte $C0 | the item
        a.b(0x38, 0xE9, 0x01).abs(0x8D, T2)                                     # (T2: level - 1)
        a.b(0xA0, 0x02)
        a.label("t_s").abs(0xB9, SUB_RM).b(0xC5, 0xEB).br(0xF0, "t_sf").b(0x88).br(0x10, "t_s").br(0x30, "t_o")
        a.label("t_sf").b(0x98, 0x18).abs(0x6D, T2).abs(0x6D, T2).abs(0x6D, T2).b(0xAA)   # X = (level - 1) * 3 + Y
        a.abs(0xBC, "slots").abs(0xAD, T).b(0xC9, UG).br(0xD0, "t_sv").b(0xA9, 0x3F)   # (UG: $FF)
        a.label("t_sv").b(0x09, 0xC0).abs(0x99, HINT_QS).br(0x30, "t_out")
        # level 9: its cellars (SUB_RM 0 / 1) -> STORE 15 / 16
        a.label("t_l9").b(0xA0, 0x01)
        a.label("t_9").abs(0xB9, SUB_RM).b(0xC5, 0xEB).br(0xF0, "t_9f").b(0x88).br(0x10, "t_9").br(0x30, "t_out")
        a.label("t_9f").abs(0xAD, T).b(0x09, 0x80).abs(0x99, STORE + S_L9).br(0x30, "t_out")
        # the overworld: a cave (the triforce caves' old men $6C / $6D), or the coast / the Armos on foot
        a.label("t_ow").b(0xA5, 0x12, 0xC9, 0x0B).br(0xD0, "t_ft")
        a.abs(0xAD, 0x0350).b(0x38, 0xE9, 0x6C, 0xC9, 0x02).br(0xB0, "t_out").b(0xA8)
        a.abs(0xAD, T).b(0x09, 0x80).abs(0x99, STORE + S_TRI).br(0x30, "t_out")
        a.label("t_ft").b(0xC9, 0x05).br(0xD0, "t_out").b(0xA5, 0xEB)
        a.b(0xA2, V10.COAST).b(0xC9, COAST_SCREEN).br(0xF0, "t_sp")
        a.b(0xA2, V10.ARMOS).b(0xC9, armos).br(0xD0, "t_out")
        a.label("t_sp").abs(0xBC, "slots").abs(0xAD, T).b(0xC9, UG).br(0xD0, "t_sw").b(0xA9, 0x3F)
        a.label("t_sw").b(0x09, 0xC0).abs(0x99, HINT_QS)
        a.label("t_out").b(0x68, 0xA8, 0x68, 0xAA).abs(0xAD, T3).b(0x60)   # (2026-12-01: the item as given, never UG)
        a.label("drops").b(*DROPS)
        a.label("slots").b(*slots)
        return a
    return build


def collect_code(rom):
    import lol_uptable as UT
    src = sources()
    ups = [(UT.ROWS[k][1][0], UT.ROWS[k][1][1]) for k in range(UT.N_UP)]

    def build(org):
        a = Asm(org)
        a.label("collect").b(0xA9, 0x00, 0xA2, 0x00)
        a.label("c_z").abs(0x9D, ROWS).abs(0x9D, ROWS + 0x100).b(0xE8).br(0xD0, "c_z")
        # the sources: saved bytes and spots
        a.b(0xA2, 0x00)
        a.label("c_s").abs(0xBD, "s_lo").b(0x85, 0x00).abs(0xBD, "s_hi").b(0x85, 0x01).b(0xA0, 0x00, 0xB1, 0x00)
        a.abs(0xBC, "s_kind").br(0xD0, "c_sp")
        a.b(0x09, 0x00).br(0x10, "c_n").b(0x29, 0x7F).br(0x10, "c_add")
        a.label("c_sp").b(0xC9, 0xFE).br(0xF0, "c_n").abs(0x8D, T).b(0x29, 0xC0, 0xC9, 0xC0).br(0xD0, "c_n")
        a.abs(0xAD, T).b(0x29, 0x3F)
        a.label("c_add").b(0xC9, NITEMS).br(0x90, "c_a2").b(0xA9, UG)
        a.label("c_a2").abs(0xBC, "s_row").abs(0x20, "add")
        a.label("c_n").b(0xE8, 0xE0, len(src)).br(0xD0, "c_s")
        # shops and other caves: owned, not shown elsewhere
        a.b(0xA2, len(OWN_EQ) - 1)
        a.label("o_l").abs(0xBD, "o_lo").b(0x85, 0x00, 0xA9, 0x06, 0x85, 0x01, 0xA0, 0x00, 0xB1, 0x00)
        a.br(0xF0, "o_n").abs(0xBC, "o_val").br(0xF0, "o_y").abs(0xDD, "o_val").br(0xD0, "o_n")
        a.label("o_y").b(0xA9, 0x01).abs(0x8D, T2).abs(0xBD, "o_it").abs(0x20, "rest")
        a.label("o_n").b(0xCA).br(0x10, "o_l")
        # cards (2 bits each), bomb upgrades ((most - 8) / 4)
        for i, (sh, it) in enumerate(CARDS):
            a.abs(0xAD, BADGES).b(*([0x4A] * sh), 0x29, 0x03).abs(0x8D, T2).b(0xA9, it).abs(0x20, "rest")
        a.abs(0xAD, MAX_BOMBS).b(0x38, 0xE9, 0x08).br(0x90, "o_b").b(0x4A, 0x4A).abs(0x8D, T2)
        a.b(0xA9, 0x24).abs(0x20, "rest")
        a.label("o_b")
        # upgrades owned
        a.b(0xA9, 0x00).abs(0x8D, T2).b(0xA2, len(ups) - 1)
        a.label("u_l").abs(0xBD, "u_lo").b(0x85, 0x00).abs(0xBD, "u_hi").b(0x85, 0x01).b(0xA0, 0x00, 0xB1, 0x00)
        a.abs(0x3D, "u_bit").br(0xF0, "u_n").abs(0xEE, T2)
        a.label("u_n").b(0xCA).br(0x10, "u_l")
        a.b(0xA9, UG).abs(0x20, "rest").b(0x60)
        # rest: A = an item, T2 how many Link has: less those on the other rows, onto the shops' row (X kept)
        a.label("rest").abs(0x8D, T3).b(0x8A, 0x48)
        a.b(0xA2, 0x00)
        a.label("r_row").b(0xE0, R_SHOPS * STRIDE).br(0xF0, "r_nr").abs(0xBD, ROWS).br(0xF0, "r_nr").abs(0x8D, T4)
        a.b(0x8A, 0xA8)
        a.label("r_it").b(0xC8).abs(0xB9, ROWS).abs(0xCD, T3).br(0xD0, "r_nx")
        a.abs(0xAD, T2).br(0xF0, "r_nx").abs(0xCE, T2)
        a.label("r_nx").abs(0xCE, T4).br(0xD0, "r_it")
        a.label("r_nr").b(0x8A, 0x18, 0x69, STRIDE, 0xAA).b(0xE0, NROWS * STRIDE).br(0x90, "r_row")
        a.label("r_ad").abs(0xAD, T2).br(0xF0, "r_x").abs(0xCE, T2).abs(0xAD, T3).b(0xA0, R_SHOPS)
        a.abs(0x20, "add").abs(0x4C, "r_ad")
        a.label("r_x").b(0x68, 0xAA, 0x60)
        # add: A = an item onto row Y (X kept)
        a.label("add").abs(0x8D, T).b(0x8A, 0x48).abs(0xB9, "rowofs").b(0xA8, 0xAA)
        a.abs(0xBD, ROWS).b(0xC9, MAXN).br(0xB0, "ad_x").abs(0xFE, ROWS)
        a.b(0x8A, 0x18).abs(0x7D, ROWS).b(0xA8).abs(0xAD, T).abs(0x99, ROWS)   # (Y = the row + its new count)
        a.label("ad_x").b(0x68, 0xAA, 0x60)
        a.label("rowofs").b(*[r * STRIDE for r in range(NROWS)])
        a.label("s_lo").b(*[s[2] & 0xFF for s in src])
        a.label("s_hi").b(*[s[2] >> 8 for s in src])
        a.label("s_kind").b(*[s[1] for s in src])
        a.label("s_row").b(*[s[0] for s in src])
        a.label("o_lo").b(*[o[0] & 0xFF for o in OWN_EQ])
        a.label("o_val").b(*[o[1] for o in OWN_EQ])
        a.label("o_it").b(*[o[2] for o in OWN_EQ])
        a.label("u_lo").b(*[u[0] & 0xFF for u in ups])
        a.label("u_hi").b(*[u[0] >> 8 for u in ups])
        a.label("u_bit").b(*[u[1] for u in ups])
        return a
    return build


def apply(rom, notes):
    """Late (lol_v10's slots dealt; before lol_genload.finish): TAKE and COLLECT in a data bank, the two far calls
    aimed at them."""
    if not _on():
        return
    import lol_v3core as V
    from lol_newups import best_in
    bt, bc = take_code(rom), collect_code(rom)
    nt, nc = len(bt(0x8000).bytes()), len(bc(0x8000).bytes())
    for bank in (13, 9, 10, 11, 12, 14):     # (2026-12-01: 14 last - some LoL-maps seeds had no room in 9-13)
        try:
            at = best_in(rom, bank, nt + nc + 2, 0x8000, 0xBB00)
        except AssertionError:
            continue
        break
    else:
        runs = {}
        for b in range(8, 15):
            base = BANK(b) - 0x8000; best = c = 0
            for x in range(0x8000, 0xC000):
                c = c + 1 if rom[base + x] == 0xFF else 0; best = max(best, c)
            runs[b] = best
        raise AssertionError(f"no room for the end screen's finds ({nt}+{nc}): largest runs {runs}")
    ta, ca = at, at + nt + 1
    place(rom, bank, ta, bt(ta).bytes())
    place(rom, bank, ca, bc(ca).bytes())
    for site, routine in ((FAR_TAKE, ta), (FAR_SHOW, ca)):
        o = BANK(0) + site - 0x8000
        assert bytes(rom[o:o + 7]) == V.far(0, 0), hex(site)
        rom[o:o + 7] = V.far(bank, routine, 0)
    notes.append(f"end screen finds: take ${ta:04X}, collect ${ca:04X} (bank {bank})")
