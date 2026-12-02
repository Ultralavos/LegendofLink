"""Legend of Link: dungeons decided by the build (owner 2026-11-24: the norm; the page's "Unseeded" option, LOL_FIXED=0,
keeps the old in-game rolls).

Without it the game rolls these itself (lol_genload): the entrance deal on a new file (DEAL), and each level's and
shrine's record the first time Link needs it (gen_make: its design, variant, enemy group, palette, boss, seed and
items). With it the build rolls them here, from the seed, with the same rules, and the ROM only copies them:
  - the deal (71 entrances): A15 never a level 1-8; among the gated screens at least one level or shrine and one
    upgrade cave;
  - the 13 records (Levels 1-9, shrines A-D): a design each that may take that slot (lol_genload's masks; no design
    twice), the variant, the enemy group (any of 3), the palette (Level 9: its own), a boss from the variant's list,
    the seed (the rooms' enemies, read by the decoder: fixed with it), and the two cellar items: not drawn yet (deck():
    levels 1-8's stairs and floor items take the item deck's next card when Link first comes to them).
Still rolled in the game: Level 9's stair item (from what Link has then), the old men's choices and the shrine prizes.
A card Link already holds three of comes as an orange XP bag (lol_bombup).
"""
import os
import random

FIXED = os.environ.get("LOL_FIXED", "1") != "0"
# (owner 2026-11-26) the page's "Upgrade mix (needs testing)": upgrades in the item deck, old men's and shrines' odds and
# level 9's potion stairs; one upgrade cave a 30-rupee secret (lol_upmix). Seeded builds only.
UPMIX = FIXED and os.environ.get("LOL_UPMIX") == "1"
# (owner 2026-12-01) the page's "Shuffle the wood sword cave" (off by default): the deal puts it on one of ZORA's
# wood sword screens (lol_entrances.WOOD_SCREENS, open from the start) that is an entrance; off, it stays on H8
WOODSHUF = FIXED and os.environ.get("LOL_WOODSWORD") == "1"   # (the norm since 2026-11-24; LOL_FIXED=0: unseeded, the old way)
_CACHE = {}
# Enemy level-ups: HeartValues' high nibble (containers - 1) as enemies see it (HVE; hard mode + 3). (Owner 2026-12-01,
# seeded: stalfos / ropes / gibdos 6, red darknuts and red octoroks 8, Aquamentus and Pols Voice 12, red Wizzrobes 13,
# Ganon's guards and the Fire Sage 14; unseeded as before.)
LV = (dict(keese=0x50, zol=0x70, hard=0x50, gibdo=0x70, brown=0x70, octorok=0x70, aqua=0xB0, pols=0xB0, bomber=0xC0, ganon=0xD0, patra=0xD0) if FIXED
      else dict(keese=0x100, zol=0x100, hard=0x70, gibdo=0x70, brown=0x80, octorok=0x90, aqua=0x90, pols=0x90, bomber=0xD0, ganon=0xF0, patra=0xE0))


def _rng(tag):
    s = os.environ.get("LOL_SEED") or os.environ.get("LOL_SET_SEED") or "0"
    return random.Random(f"lol fixed {tag} {s}")


# (owner 2026-12-01) the page's enemy and boss Health / Level-up settings (seeded): Normal, +/-2 or +/-4. Each enemy
# (and each boss; never Ganon) gets its own offset in the range: health (the monsters' health table, a nibble: 0-15,
# and every leveled form's health the code sets) and the heart containers its level-ups come at (3-16 containers;
# HVE's values $20-$F0). Offsets 0 leave every byte as it was.
SCALE = {k: (int(os.environ.get(e) or 0) if FIXED else 0)
         for k, e in (("ehp", "LOL_ENEMY_HP"), ("elv", "LOL_ENEMY_LV"), ("bhp", "LOL_BOSS_HP"), ("blv", "LOL_BOSS_LV"))}
assert all(v in (0, 2, 4) for v in SCALE.values()), SCALE
# monster families (one offset each; Ganon $3E, the traps, flames, bubbles, people and the like never change)
ENEMY_FAMILIES = {"lynel_blue": (0x01,), "lynel_red": (0x02,), "moblin_blue": (0x03,), "moblin_red": (0x04,),
                  "goriya_blue": (0x05,), "goriya_red": (0x06,), "octorok_red": (0x07, 0x08),
                  "octorok_blue": (0x09, 0x0A), "darknut_red": (0x0B,), "darknut_blue": (0x0C,),
                  "tektite_blue": (0x0D,), "tektite_red": (0x0E,), "leever_blue": (0x0F,), "leever_red": (0x10,),
                  "zora": (0x11,), "vire": (0x12,), "zol": (0x13,), "gel": (0x14, 0x15), "pols": (0x16,),
                  "likelike": (0x17,), "peahat": (0x1A,), "keese_blue": (0x1B,), "keese_red": (0x1C,),
                  "keese_dark": (0x1D,), "armos": (0x1E,), "ghini": (0x21, 0x22), "wizzrobe_red": (0x23,),
                  "wizzrobe_blue": (0x24,), "wallmaster": (0x27,), "rope": (0x28,), "stalfos": (0x2A,),
                  "gibdo": (0x30,), "lanmola_red": (0x3A,), "lanmola_blue": (0x3B,), "moldorm": (0x41,),
                  "patra": (0x47, 0x48), "patra_eye": (0x26,)}
BOSS_FAMILIES = {"dodongo_3": (0x31,), "dodongo_1": (0x32,), "gohma_blue": (0x33,), "gohma_red": (0x34,),
                 "digdogger_3": (0x38,), "digdogger_1": (0x39,), "digdogger_mini": (0x18,), "manhandla": (0x3C,),
                 "aqua": (0x3D,), "gleeok": (0x42, 0x43, 0x44, 0x45), "gleeok_head": (0x46,)}
# the level-ups (lol_fixed.LV's names, and the ones written in their modules)
ENEMY_LEVELS = ("keese", "zol", "gibdo", "darknut", "octorok", "pols", "wizzrobe", "patra", "moblin", "goriya")
BOSS_LEVELS = ("aqua", "gleeok", "dodongo", "digdogger", "gohma")


def _offsets(tag, keys, k):
    if not k:
        return {key: 0 for key in keys}
    r = _rng(tag)
    return {key: r.randint(-k, k) for key in sorted(keys)}


HP_OFF = {}
for _fam, _ts in _offsets("enemy health", ENEMY_FAMILIES, SCALE["ehp"]).items():
    HP_OFF.update({t: _ts for t in ENEMY_FAMILIES[_fam]})
for _fam, _ts in _offsets("boss health", BOSS_FAMILIES, SCALE["bhp"]).items():
    HP_OFF.update({t: _ts for t in BOSS_FAMILIES[_fam]})
LV_OFF = {**_offsets("enemy levels", ENEMY_LEVELS, SCALE["elv"]), **_offsets("boss levels", BOSS_LEVELS, SCALE["blv"])}


def hp(t, base):
    """A health value ($10 a point) for monster type t: base moved by t's offset, 0-15 points."""
    o = HP_OFF.get(t, 0)
    return base if not o else max(0, min(15, (base >> 4) + o)) << 4


def lvl(kind, base):
    """A level-up's HVE value ((containers - 1) << 4) for kind: base moved by its offset, 3-16 containers."""
    o = LV_OFF.get(kind, 0)
    return base if not o else (max(3, min(16, (base >> 4) + 1 + o)) - 1) << 4


for _n, _k in (("keese", "keese"), ("zol", "zol"), ("gibdo", "gibdo"), ("brown", "darknut"), ("octorok", "octorok"),
               ("aqua", "aqua"), ("pols", "pols"), ("bomber", "wizzrobe"), ("patra", "patra")):
    LV[_n] = lvl(_k, LV[_n])


def scale_health(rom, notes):
    """lol_build, after Mix enemy groups: the health table (bank 7 $FB4E, a nibble a type: even types high),
    in the fixed bank's copy too."""
    if not any(HP_OFF.values()):
        return
    from lol_af import BANK
    at = BANK(7) + 0xFB4E - 0xC000
    spots = [at] + ([at + 0x20000] if len(rom) > 0x20010 else [])     # (a 256K ROM: bank 15 is the fixed bank)
    out = []
    for t, o in sorted(HP_OFF.items()):
        if not o:
            continue
        for a in spots:
            b = rom[a + t // 2]
            v = b >> 4 if t % 2 == 0 else b & 0x0F
            n = max(0, min(15, v + o))
            rom[a + t // 2] = (n << 4 | b & 0x0F) if t % 2 == 0 else (b & 0xF0 | n)
        out.append(f"${t:02X} {v}->{n}")
    notes.append("health: " + ", ".join(out))


def deal(info):
    """The entrances' contents, lol_entrances' order (info: lol_genload.deal_info): 71 shuffled, and the wood sword
    cave on H8 (the 72nd) or, shuffled (WOODSHUF), on one of its screens."""
    if "deal" in _CACHE:
        return _CACHE["deal"]
    import lol_entrances as E
    cont, a15, gated, ents = info
    rng = _rng("deal")
    wood_ok = [i for i, s in enumerate(ents) if s in E.WOOD_SCREENS]
    from lol_af import screen
    nolv = [ents.index(screen(n)) for n in E.NO_LEVEL if screen(n) in ents]
    assert a15 in nolv
    assert len(cont) == len(ents) == 72 and cont[71] == E.WOOD and wood_ok
    dun = lambda c: 0x01 <= c <= 0x0D
    gone = None
    if UPMIX:                       # (upgrade mix: the gone cave a 30-rupee secret; lol_upgrades' SHOPS order: 12, 11, 8)
        gone = (0x1C, 0x1B, 0x18)[gone_cave()]
    for _ in range(10000):
        d = cont[:71]
        rng.shuffle(d)
        if gone is not None:
            d = [E.SECRET30 if c == gone else c for c in d]
        if WOODSHUF:                # (the wood sword cave on one of its screens; the rest in order around it)
            w = wood_ok[rng.randrange(len(wood_ok))]
            d = d[:w] + [E.WOOD] + d[w:]
        else:
            d = d + [E.WOOD]        # (H8, the 72nd)
        if any(1 <= d[i] <= 8 for i in nolv):
            continue
        break                       # (owner 2026-12-01: no gated-screen rule any more - the deal is the build's)
    else:
        raise AssertionError("no deal")
    _CACHE["deal"] = d
    return d


def records():
    """13 records of 5 bytes (slot order: Levels 1-9, shrines A-D); Level 9's item byte 0 (rolled in the game)."""
    if "rec" in _CACHE:
        return _CACHE["rec"]
    import lol_genload as GL
    ds, out = GL.build_variants()
    nd = len(ds)
    masks = [GL.slot_mask(d[2]) for d in ds]
    rng = _rng("records")
    dests = GL.DESTS
    opts = {dst: [x for x in range(nd) if masks[x] >> dst & 1] for dst in dests}
    for dst, o in opts.items():
        assert o, f"no design for slot {dst}"

    def solve(order, used):
        if not order:
            return {}
        dst = order[0]
        cand = [x for x in opts[dst] if x not in used]
        rng.shuffle(cand)
        for x in cand:
            rest = solve(order[1:], used | {x})
            if rest is not None:
                return {dst: x, **rest}
        return None
    order = sorted(dests, key=lambda t: (len(opts[t]), rng.random()))
    pick = solve(order, frozenset())
    assert pick is not None, "no design assignment"
    # (owner 2026-11-26) among the 12 levels 1-8 and shrines: each enemy group (3) and each boss graphics set (2:
    # Aquamentus / Dodongos / Digdogger, or Manhandla / Gleeok / Gohma, which a record without a boss loads) in at
    # least 3; the variants, groups and bosses rolled again until so
    for attempt in range(10000):
        recs = []
        for dst in dests:
            d = pick[dst]
            ci = GL.SLOT_CLASS[dst]
            v = rng.randrange(GL.K)
            g = rng.randrange(3)
            b1 = v | g << 2 | ((0x80) if dst == 9 else rng.randrange(9) << 4)
            bosses = tuple(out[(d, ci)][v].get("bosses", ()))
            boss = rng.choice(bosses) if bosses else 0
            seed = rng.randrange(1, 256)
            if dst == 9:
                items = 0
            else:               # (owner 2026-11-26) both drawn from the item deck when Link first comes to them
                cel = lambda: rng.choices(range(5), weights=(13, 13, 13, 13, 12))[0]
                cel(), cel()    # (the old rolls kept, so the rest of the seed stays as it was)
                items = UNDRAWN | UNDRAWN << 3
            recs.append([d + 1, b1, boss, seed, items])
        if mix_ok(recs, dests):
            break
    else:
        raise AssertionError("no records with every enemy group and boss set in 3")
    _CACHE["rec"] = recs
    return recs


MIN_EACH = 3
UNDRAWN = 7                             # a record's cellar item not drawn yet (lol_genload's citems: $FF)
CARD_EACH = 3


def spots():
    """The item spots of levels 1-8 this seed: each level's cellars, then its floor item room, at most two (lol_genload's
    nf code); level 2 outside 2Q-4Q only its floor item."""
    import lol_genload as GL, lol_sets
    ds, out = GL.build_variants()
    fl = GL.floor_levels()
    n = 0
    for dst, r in zip(GL.DESTS, records()):
        if not 1 <= dst <= 8:
            continue
        var = out[(r[0] - 1, GL.SLOT_CLASS[dst])][r[1] & 3]
        if dst == 2 and not lol_sets.quest_l2():
            n += 1
        else:
            n += min(2, len(var.get("item_stairs", ())) + (1 if dst in fl else 0))
    return n


def deck():
    """(owner 2026-11-26) The item deck: every item spot of levels 1-8 takes its next card the first time Link comes to it
    (its cellar, its room). One to three (the seed's) of each card S / D / X, then XP bags (+15, +25, +15, ...) to one a spot; shuffled
    with the seed. Values: lol_genload's citems indexes (0-2 cards S / D / X, 3 the +15 bag, 4 the +25)."""
    if "deck" in _CACHE:
        return _CACHE["deck"]
    import lol_v10 as V10
    if V10.ON:                      # (1.0: kinds, lol_v10's deck; the upgrade card's place its own)
        _CACHE["deck"], _CACHE["upos"] = V10.deck()
        return _CACHE["deck"]
    n = spots()
    rng = _rng("deck")
    if UPMIX:                       # (the upgrade card: kept apart, lol_upmix's UPOS; the deck one card shorter)
        n -= 1
    # (owner 2026-11-26) each card 1-3 of (the seed's), the rest XP bags
    cards = [c for c in range(3) for _ in range(rng.randint(1, CARD_EACH))]
    if n < len(cards):
        rng.shuffle(cards)
        d = cards[:n]
    else:
        d = cards + [3 + (k & 1) for k in range(n - len(cards))]
    rng.shuffle(d)
    _CACHE["deck"] = d
    _CACHE["upos"] = rng.randrange(n + 1)
    return d


def upos():
    """Upgrade mix: the upgrade card's place in the deck at the start (lol_upmix: each container Link gains moves it
    one closer to the next card)."""
    deck()
    return _CACHE["upos"]


def gone_cave():
    """Upgrade mix: the upgrade cave (0-2: lol_upgrades' SHOPS order) that is a 30-rupee secret this seed; its code
    (+ 1) marks an upgrade taken elsewhere in the lines."""
    return _rng("gone cave").randrange(3)


def mix_ok(recs, dests):
    import lol_gen as G
    rest = [r for dst, r in zip(dests, recs) if dst != 9]
    groups = [r[1] >> 2 & 3 for r in rest]
    sets = [1 if r[2] in G.BOSS_GROUP_A else 0 for r in rest]
    return all(groups.count(k) >= MIN_EACH for k in range(3)) and all(sets.count(k) >= MIN_EACH for k in range(2))


def describe():
    import lol_genload as GL
    ds, _ = GL.build_variants()
    names = [f"L{i}" for i in range(1, 10)] + [f"S{c}" for c in "ABCD"]
    return ", ".join(f"{n} {ds[r[0] - 1][2]}" for n, r in zip(names, records()))
