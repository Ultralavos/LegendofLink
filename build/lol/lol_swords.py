"""Legend of Link: the sword caves. A11's (cave 2) gives the white sword once Link has 4 triforces; C2's (cave 3)
gives the silver arrows once he has all 8 (2026-11-25: the first item he can use of lol_upgrades.MS_LIST - silver
arrows, magic key, book, sword, ring, bow, ladder, recorder, bracelet, raft, wand - else a red potion). The caves' heart check (bank 1 $88FC: LDY #$40 or #$B0 / CPY HeartValues)
counts the triforce pieces instead. Their old men get their own texts (quotes 5 and 15: the door repair's and the
expensive shop's, both unused now that those caves are shops)."""
import os
import sys
from lol_af import Asm, BANK, place, patch

CODE = 0x9ED4                                  # bank 1 free from $9ED4 (DemoBackgroundPatterns ends at $9ED3)
TEXT_AT = 0xBCA4
CAVE_WARES, CAVE_QUOTES = 0x18610, 0x45B2      # file offsets
QUOTE_PTRS = 0x4010                            # bank 1 $8000: a pointer per quote
WHITE_CAVE, MAGIC_CAVE = 2, 3
TEXTS = {5: ["DO YOU HAVE 4", "TRIFORCES YET?"],
         15: ["YOU CAN HAVE THESE ONCE", "YOU HAVE ALL 8 TRIFORCES"]}
CAVE_TEXT = {WHITE_CAVE: 5, MAGIC_CAVE: 15}
SILVER_ARROWS = 0x09


# (1.0, owner 2026-11-28) level 9's triforce-check old man: "usually I'm gone, ..." with N, the triforce pieces level 9
# asks for: 8 (LOL_TRI9: for a page setting later). His text in bank 1's free run below lol_rodsong's COMMON ($BEBD).
L9_TEXT_AT, L9_TEXT_END = 0xBE20, 0xBEBD


def tri9_need():
    return int(os.environ.get("LOL_TRI9", "8"))


def l9_lines():
    return ["USUALLY I'M GONE. MOST", "WAIT TO COME HERE WITH", f"{tri9_need()} TRIFORCE PIECES."]


def apply(rom: bytearray, notes: list) -> None:
    import lolpaths
    for p in (lolpaths.ZORA, lolpaths.Q3B):
        if p not in sys.path:
            sys.path.insert(0, p)
    from zora.rom.serialize.text import _encode_quote
    import build_mock as base
    a = Asm(CODE)
    # triforce pieces (bits of $0671) >= 4 (cave 2's person $6C) or 8: carry set
    a.label("tri").abs(0xAD, 0x0671).b(0xA0, 0x00)
    a.label("t_lp").b(0xC9, 0x00).br(0xF0, "t_dn").b(0x0A).br(0x90, "t_lp").b(0xC8).br(0xD0, "t_lp")
    import lol_v10 as V10
    a.label("t_dn").abs(0xAD, 0x0350).b(0xC9, 0x6C).br(0xF0, "t_w").b(0xC0, V10.tri8_count() if V10.ON else 0x08, 0x60)
    a.label("t_w").b(0xC0, V10.tri4_count() if V10.ON else 0x04, 0x60)
    import lol_v10 as V10
    texts = dict(TEXTS)
    need4 = 4
    if V10.ON:                                 # (1.0: 3-5 triforces, the seed's)
        need4 = V10.tri4_count()
        texts[5] = [f"DO YOU HAVE {need4}", "TRIFORCES YET?"]
        texts[15] = [f"DO YOU HAVE {V10.tri8_count()}", "TRIFORCES YET?"]      # (6-8, the seed's)
    tx = Asm(TEXT_AT)                          # the two quotes (bank 1's common-area tail: free in every bank)
    for q, lines in texts.items():
        tx.label(f"q{q}").b(*_encode_quote(base.centered(lines)))
    code = a.bytes()
    place(rom, 1, CODE, code)
    tcode = tx.bytes()
    assert TEXT_AT + len(tcode) <= 0xBD00
    place(rom, 1, TEXT_AT, tcode)
    t = a.labels["tri"]
    patch(rom, 1, 0x88FC, bytes.fromhex("a040ad5003c96cf002a0b0cc6f06f0039001"),
          bytes([0x20, t & 0xFF, t >> 8, 0xB0, 0x890F - 0x8901, 0x60]))
    for q in TEXTS:
        p = tx.labels[f"q{q}"]
        rom[QUOTE_PTRS + 2 * q:QUOTE_PTRS + 2 * q + 2] = bytes([p & 0xFF, p >> 8])
    for cave, q in CAVE_TEXT.items():
        rom[CAVE_QUOTES + cave] = (rom[CAVE_QUOTES + cave] & 0xC0) | (2 * q)
    w = CAVE_WARES + 3 * MAGIC_CAVE + 1
    assert rom[w] & 0x3F == 0x03 and rom[CAVE_WARES + 3 * WHITE_CAVE + 1] & 0x3F == 0x02
    rom[w] = (rom[w] & 0xC0) | SILVER_ARROWS
    if V10.ON:                                 # (1.0, owner 2026-11-28) level 9's triforce-check old man (quote 34)
        q9 = Asm(L9_TEXT_AT)
        q9.b(*_encode_quote(base.centered(l9_lines())))
        q9b = q9.bytes()
        assert L9_TEXT_AT + len(q9b) <= L9_TEXT_END, len(q9b)
        place(rom, 1, L9_TEXT_AT, q9b)
        rom[QUOTE_PTRS + 2 * 34:QUOTE_PTRS + 2 * 34 + 2] = bytes([L9_TEXT_AT & 0xFF, L9_TEXT_AT >> 8])
    notes.append(f"sword caves: white sword cave at {need4} triforces, the 8-triforce cave's list at {V10.tri8_count() if V10.ON else 8} ({len(code)} + {len(tcode)} bytes)")
