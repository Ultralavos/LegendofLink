"""Dungeon sets for the randomizer page (docs/dungeon-sets.md).

A set is four grids in the shape lol_genload reads from v2_grids/grids.txt: per grid (1-4) 8 rows of 16 squares,
each square '.' (free: cellars) or a letter, the letter's dungeon name, and each dungeon's level classes.

Shapes (the owner's rules, 2026-11-24; seeded games since 2026-11-28: grid 3 holds 3, grid 1 4-6, grid 2 5-7,
grid 4 6-8, each shape grown in a style of its own, plan_sizes_v10 / STYLES): grid 4 holds 8 random shapes, grid 2 holds 6, grid 1 holds 4, grid 3 holds
3; a shape is 12-60 rooms. By room count: levels 1-3 and the shrines 12-20, levels 4-5 15-30, levels 6-8 20-45,
level 9 30-60. The sizes are drawn so every level has at least one shape (7 of 12-20 for levels 1-3 and the four
shrines, 2 of 15-30, 3 of 20-45, 1 of 30-60), and each grid keeps the free squares its shapes' cellars need.
"""
import random

ROWS, COLS = 8, 16
LETTERS = "ABCDEFGHIJKLMNOP"
COUNTS = {4: 8, 2: 6, 1: 4, 3: 3}               # shapes per grid
RANGES = {"L13": (12, 20), "SH": (12, 20), "L45": (15, 30), "L68": (20, 45), "L9": (30, 60)}
CLASSES_BY_RANGE = {"L13": ("L1", "L2", "L3"), "SH": ("SA", "SB", "SC", "SD"), "L45": ("L4", "L5"),
                    "L68": ("L6", "L7", "L8"), "L9": ("L9",)}


def classes_for(n):
    """The level classes a shape of n rooms may be."""
    out = []
    for k, (lo, hi) in RANGES.items():
        if lo <= n <= hi:
            out += CLASSES_BY_RANGE[k]
    return tuple(out)


def free_needed(sizes, pools=None):
    """Free squares a grid's shapes need: two item cellars per shape (plus two), and the transport cellars (7 on a
    grid with level 9's shape, else 3)."""
    nine = pools is not None and "L9" in pools
    return 2 * len(sizes) + 2 + (7 if nine else 3)


def plan_sizes(rng):
    """The sizes per grid: grid 4 (8 shapes) 12-14 rooms, grid 2 (6) 15-22, grid 1 (4) 20-30, grid 3 (3, the
    large ones) 30-40; each grid keeps the free squares its cellars need. (Seeded, owner 2026-11-28: the counts
    are rolled, plan_sizes_v10.)"""
    import lol_fixed
    if lol_fixed.FIXED:
        return plan_sizes_v10(rng)
    while True:
        sizes = {4: sorted(rng.randint(12, 14) for _ in range(8)), 2: [rng.randint(15, 22) for _ in range(6)],
                 1: [rng.randint(20, 30) for _ in range(4)], 3: [rng.randint(30, 40) for _ in range(3)]}
        pools = {4: [], 2: [], 1: [], 3: ["L9"]}            # (grid 3 holds level 9: its transport cellars)
        if all(sum(sizes[g]) + free_needed(sizes[g], pools[g]) <= ROWS * COLS - 6 for g in sizes):
            return sizes, pools


def plan_sizes_v10(rng):
    """(Seeded, owner 2026-11-28) grid 3 holds 3 shapes (30-40 rooms: level 9's grid), grid 1 4-6 (15-30), grid 2
    5-7 (12-22), grid 4 6-8 (12-14: the shrines'); each grid keeps the free squares its cellars need."""
    while True:
        n = {3: 3, 1: rng.randint(4, 6), 2: rng.randint(5, 7), 4: rng.randint(6, 8)}
        rr = {3: (30, 40), 1: (15, 35), 2: (12, 22), 4: (12, 14)}   # (owner 2026-12-01: grid 1 15-35)
        sizes = {g: [rng.randint(*rr[g]) for _ in range(n[g])] for g in (4, 2, 1, 3)}
        sizes[4].sort()
        pools = {4: [], 2: [], 1: [], 3: ["L9"]}
        if all(sum(sizes[g]) + free_needed(sizes[g], pools[g]) <= ROWS * COLS - 6 for g in sizes):
            return sizes, pools


# The owner's order (2026-11-24): each level takes one shape, at random among those left that it may use (its
# grids and its size range). The shrines take the four smallest of the 8-shape grid.
# (owner 2026-12-01) the shrines first - the four smallest shapes in one piece (shrines are never in pieces) - then
# levels 9 down to 1, each by its size range alone (the grids listed are no longer used)
ORDER = (("SH", (4,)), ("L9", (3,)), ("L8", (1, 3)), ("L7", (1, 3)), ("L6", (2, 1, 3)), ("L5", (2, 1)),
         ("L4", (2, 1)), ("L3", (4, 2)), ("L2", (4, 2)), ("L1", (4, 2)))
SIZE_OF = {"L9": "L9", "L8": "L68", "L7": "L68", "L6": "L68", "L5": "L45", "L4": "L45",
           "L1": "L13", "L2": "L13", "L3": "L13"}


def assign(shapes, rng):
    """shapes: [(grid, name, rooms, pieces)] -> {name: level class}, in the owner's order."""
    left = list(shapes)
    out = {}
    for cls, grids in ORDER:            # (owner 2026-12-01: by size alone, any grid)
        if cls == "SH":
            small = sorted((s for s in left if s[3] == 1), key=lambda s: (s[2], s[1]))[:4]
            if len(small) < 4:
                return None
            rng.shuffle(small)
            for sh, s in zip(("SA", "SB", "SC", "SD"), small):
                out[s[1]] = sh
                left.remove(s)
            continue
        lo, hi = RANGES[SIZE_OF[cls]]
        can = [s for s in left if lo <= s[2] <= hi]
        if not can:
            return None
        s = rng.choice(can)
        out[s[1]] = cls
        left.remove(s)
    return out


# (seeded, owner 2026-11-28) wild shapes: each shape grows in a style of its own, not only the blob
STYLES = ("blob", "snake", "branch", "arms")


def _style(rng):
    import lol_fixed
    return rng.choice(STYLES) if lol_fixed.FIXED else "blob"


def _grow(grid, start, size, rng, style="blob"):
    """A shape of size rooms from start. Its next room is a free square next to it, weighted by style: blob prefers
    squares touching two or more of its rooms; snake, one touching only the room just added; branch, ones touching
    only one room (a tree); arms, ones that carry a straight line on (two in a row behind)."""
    cells = [start]
    grid[start] = -2
    frontier = set()

    def add_front(c):
        r, k = divmod(c, COLS)
        for dr, dk in ((-1, 0), (1, 0), (0, -1), (0, 1)):
            rr, kk = r + dr, k + dk
            if 0 <= rr < ROWS and 0 <= kk < COLS and grid[rr * COLS + kk] == -1:
                frontier.add(rr * COLS + kk)
    add_front(start)
    while len(cells) < size:
        if not frontier:
            return None
        fl = sorted(frontier)
        w = []
        last = cells[-1]
        for c in fl:
            r, k = divmod(c, COLS)
            ns = [(r + dr) * COLS + k + dk for dr, dk in ((-1, 0), (1, 0), (0, -1), (0, 1))
                  if 0 <= r + dr < ROWS and 0 <= k + dk < COLS and grid[(r + dr) * COLS + k + dk] == -2]
            t = len(ns)
            if style == "blob":                 # blobby: prefer squares touching two or more of the shape
                w.append(1 + 3 * (t - 1))
            elif style == "snake":
                w.append((8 if last in ns else 1) if t == 1 else 0.15)
            elif style == "branch":
                w.append({1: 4, 2: 1}.get(t, 0.2))
            else:                               # arms: straight on from a room with one behind it
                p = ns[0]
                pr, pk = divmod(p, COLS)
                br, bk = 2 * pr - r, 2 * pk - k
                line = t == 1 and 0 <= br < ROWS and 0 <= bk < COLS and grid[br * COLS + bk] == -2
                w.append(6 if line else 1 if t == 1 else 0.2)
        c = rng.choices(fl, weights=w)[0]
        frontier.discard(c)
        grid[c] = -2
        cells.append(c)
        add_front(c)
    return cells


def map_ok(cells):
    """The level map (minimap) of these rooms fits the game's 45-byte drawing block."""
    import lolpaths  # noqa: F401
    from zora.generate.shapes.minimap import synthesize_minimap
    try:
        synthesize_minimap(set(cells))
        return True
    except AssertionError:
        return False


def _pieces(cells):
    import lol_gen as G
    return len(set(G.pieces(set(cells)).values()))


def _segments(n, rng):
    """(owner 2026-12-01, seeded) a shape's pieces: most whole, some in 2 or 3 (each at least 5 rooms), joined in
    the game by transport stairs."""
    import lol_fixed, os
    k = rng.choices((1, 2, 3), (6, 3, 1))[0] if lol_fixed.FIXED else 1
    if os.environ.get("LOL_SEGMENTS") != "1":    # (the page's "Segmented levels", off by default)
        k = 1
    k = max(1, min(k, n // 5))
    parts = [n // k] * k
    for j in range(n - sum(parts)):
        parts[j] += 1
    return parts


def _grow_shape(grid, n, rng, whole=False):
    """A shape of n rooms in one or more pieces (each grown on its own); None if it doesn't fit."""
    got = []
    for part in ([n] if whole else _segments(n, rng)):
        empty = [c for c in range(ROWS * COLS) if grid[c] == -1]
        if not empty:
            return None
        cells = _grow(grid, rng.choice(empty), part, rng, _style(rng))
        if cells is None:
            for c in got:
                grid[c] = -1
            return None
        got += cells
    return got


def _take_rooms(grid, sizes, want, rng):
    """(owner 2026-12-01) too few free squares for the cellars: rooms of the grid's largest shape (any room whose
    loss keeps its pieces and its map) become free squares. False if none can go."""
    while sum(1 for c in grid if c == -1) < want:
        big = max(range(len(sizes)), key=lambda i: sum(1 for c in grid if c == i))
        mine = [c for c in range(ROWS * COLS) if grid[c] == big]
        np = _pieces(mine)
        opts = [c for c in mine if _pieces([x for x in mine if x != c]) == np]
        rng.shuffle(opts)
        for c in opts:
            rest = [x for x in mine if x != c]
            if map_ok(rest):
                grid[c] = -1
                break
        else:
            return False
    return True


def make_grid(sizes, rng, pools=None, tries=2000, pre=(), whole=False):
    """Place the shapes (largest first) on an 8x16 grid; None if they don't fit. pre: squares taken first (-3: a
    fixed shape, lol_hshrine's). (Seeded, owner 2026-12-01: shapes may come in pieces; short of free squares for
    the cellars, the largest shape gives up rooms.)"""
    import lol_fixed
    for _ in range(tries):
        grid = [-1] * (ROWS * COLS)
        for c in pre:
            grid[c] = -3
        shapes, ok = [], True
        for i, n in sorted(enumerate(sizes), key=lambda x: -x[1]):
            cells = _grow_shape(grid, n, rng, whole)
            if cells is None or not map_ok(cells):
                ok = False
                break
            for c in cells:
                grid[c] = i
            shapes.append((i, cells))
        if not ok:
            continue
        want = free_needed(sizes, pools) + sum(_pieces(cs) - 1 for _, cs in shapes)
        if sum(1 for c in grid if c == -1) >= want:
            return grid
        if lol_fixed.FIXED and _take_rooms(grid, sizes, want, rng):
            return grid
    return None


def shapes_set(seed):
    """Four grids of random shapes: {grid: {"rows": [...], "names": {letter: name}, "classes": {name: (...)}}}.
    Each level and shrine gets one shape (assign); the eight left over stay on their grids, unused."""
    rng = random.Random(seed)
    while True:
        sizes, pools = plan_sizes(rng)
        out, ok, shapes = {}, True, []
        k = 0
        import lol_hshrine                  # (owner 2026-11-29) Shrine-heart's L, on grid 4 before its shapes
        hs = lol_hshrine.CELLS if lol_hshrine.ACTIVE else ()
        if hs and sum(sizes[4]) + len(hs) + free_needed(sizes[4], pools[4]) > ROWS * COLS - 6:
            continue
        grids = {}
        for gi in (1, 2, 3, 4):
            grid = make_grid(sizes[gi], rng, pools[gi], pre=hs if gi == 4 else ())
            if grid is None:
                ok = False
                break
            grids[gi] = grid
            names = {}
            for i, n in enumerate(sizes[gi]):
                k += 1
                names[LETTERS[i]] = f"Shape {k}"
                mine = [c for c in range(ROWS * COLS) if grid[c] == i]
                shapes.append((gi, f"Shape {k}", len(mine), _pieces(mine)))   # (rooms given up: fewer)
            out[gi] = {"names": names, "classes": {}}
        if not ok:
            continue
        got = assign(shapes, rng)
        if got is None:
            continue
        # (owner 2026-12-01) picked by size alone, so each grid's cellars checked now: short of free squares, its
        # largest shape gives up rooms
        for gi in (1, 2, 3, 4):
            grid = grids[gi]
            letter = {nm: LETTERS.index(L) for L, nm in out[gi]["names"].items()}
            des = [(nm, got[nm], [c for c in range(ROWS * COLS) if grid[c] == letter[nm]])
                   for nm in out[gi]["names"].values() if nm in got]
            if not _take_rooms(grid, sizes[gi], need(des), rng):
                ok = False
                break
            out[gi]["rows"] = ["".join("*" if grid[r * COLS + c] == -3 else "." if grid[r * COLS + c] < 0 else
                                       LETTERS[grid[r * COLS + c]] for c in range(COLS)) for r in range(ROWS)]
        if not ok:
            continue
        for gi, nm, _, _ in shapes:
            out[gi]["classes"][nm] = (got[nm],) if nm in got else ()
        return out


# --- quests, Random and Mixed (docs/dungeon-sets.md) ---

SOURCES = ("1q", "2q", "3q", "4q", "lol", "shapes")
# LoL's pools (v2_grids/grids.txt, 2026-11-20)
LOL_SHRINES = {"Giraffe", "Cactus", "Bat", "Face", "Pompadour", "Piranha", "Sock Puppet"}
LOL_LEVELS = {"Vice", "Anteater", "Elephant", "Robber", "Whale", "Poodle", "Unicorn", "Gecko", "Stallion", "Rook",
              "Bell"}
LOL_NINES = {"Serpent", "Balloon", "Ghost", "Hero", "Hellhound"}
LOL_LEVELS |= {"Hero", "Hellhound", "Bomb", "Candle", "Guillotine", "Bird", "Broken Reticle", "Ladle",   # (grids 7-9: their
               "Notes", "Pyramids", "Heart", "Bull", "Periscope"}                                #  classes say which)
LOL_SHRINES |= {"Guillotine", "Bird", "Broken Reticle", "Ladle", "Bull", "Notes", "Periscope", "Question Mark"}
SHRINES = ("SA", "SB", "SC", "SD")
LEVEL_RANGE = {"L1": "L13", "L2": "L13", "L3": "L13", "L4": "L45", "L5": "L45", "L6": "L68", "L7": "L68",
               "L8": "L68", "L9": "L9"}


def _rc(c):
    return divmod(c, COLS)


def _shift(cells, dr, dc):
    out = []
    for c in cells:
        r, k = _rc(c)
        r, k = r + dr, k + dc
        if not (0 <= r < ROWS and 0 <= k < COLS):
            return None
        out.append(r * COLS + k)
    return out


def _fresh_shape(n, rng):
    """One random shape of n rooms on an empty grid (its map fits)."""
    while True:
        grid = [-1] * (ROWS * COLS)
        cells = _grow(grid, rng.randrange(ROWS * COLS), n, rng)
        if cells and map_ok(cells):
            return sorted(cells)


def _lol_pool():
    """LoL's designs: [(name, cells, block, classes)] (grids 1-4, and grids 7 and 8)."""
    import lol_genload as GL
    ds, _ = GL.lol_designs()
    out = [(nm, cells, f"lol:{gi}", GL.classes_of(nm)) for gi, _, nm, cells, _ in ds]
    g = lol_grids()
    for gi in (7, 8, 9):
        out += [(nm, sorted(cs), f"lol:{gi}", EXTRA_CLASSES[nm]) for nm, cs in sorted(g[gi]["des"].items())]
    return out


def lol_alt_set(swap2, swap3):
    """The plain LoL set with grid 8 (Broken Reticle, Bomb, Candle, Guillotine, Bird, Ladle) or 9 (Notes, Question Mark,
    Pyramids, Heart, Bull, Periscope) in grid 2's place (swap2: 8 or 9, or 0) and / or grid
    7 (the Hero and the Hellhound) in grid 3's (the Ghost, the Gecko and the Balloon); the other grids as they are,
    every design with LoL's own classes."""
    import lol_genload as GL
    g = lol_grids()
    out = {}
    for slot, src in ((1, 1), (2, swap2 or 2), (3, 7 if swap3 else 3), (4, 4)):
        names = sorted(g[src]["des"])
        letters = {nm: LETTERS[i] for i, nm in enumerate(names)}
        occ = {c: nm for nm in names for c in g[src]["des"][nm]}
        rows = ["".join(letters[occ[r * COLS + c]] if r * COLS + c in occ else "." for c in range(COLS))
                for r in range(ROWS)]
        out[slot] = {"rows": rows, "names": {letters[nm]: nm for nm in names},
                     "classes": {nm: EXTRA_CLASSES.get(nm) or GL.classes_of(nm) for nm in names},
                     "hidden": dict(g[src]["hidden"])}
    return out


def quest_l2():
    """2Q, 3Q and 4Q keep their own level 2 (its item stairs and floor item as the quest has them); the other sets
    play level 2 as LoL's (its stairs block reveals nothing: a floor item)."""
    import os
    return os.environ.get("LOL_SET", "lol") in ("2q", "3q", "4q")


def quest_counts(cls, rule):
    """A quest level's (item stairs, transports) from its rule: level 2's stairs stay LoL's (a floor item), level 9
    keeps two cellars (its record's item and the red potion), at most two (the level header's)."""
    items, trans = rule[0], rule[1]
    if cls == "L9":
        items = 2
    return min(items, 2), trans


def cellar_need(cls, cells=(), rule=None):
    """(item cellars, transport cellars) a design of this level class takes on its grid: LoL's item stairs per class
    (level 2's is a floor item: its cellar shares another's; shrines none), and its transports: one per extra piece
    of its footprint plus the class's own (lol_gen.generate)."""
    import lol_gen as G
    grp = G.GROUP[cls]
    items = 0 if cls == "L2" else G.ITEM_STAIRS[grp]
    pieces = len(set(G.pieces(set(cells)).values())) if cells else 1
    if rule is not None:                  # a quest's own stair rules (lol_quests.rules)
        qi, qt = quest_counts(cls, rule)
        return (0 if cls == "L2" and not quest_l2() else qi), max(qt, pieces - 1)
    return items, G.TRANSPORTS.get(grp, 0) + pieces - 1


def need(des):
    """Free squares a grid needs for its designs' cellars: des [(name, class, cells)]."""
    return sum(sum(cellar_need(c, cs)) for _, c, cs in des) + (1 if des and all(c == "L2" for _, c, _ in des) else 0)


def pack(fps, rng, tries=300):
    """fps: [dict(name, cls, block, cells)] -> at most four grids, each design at its own place on a grid of its
    block when it fits there, else moved (whole) to wherever it fits; every grid keeps its cellars' free squares."""
    for t in range(tries):
        grids = []
        order = sorted(fps, key=lambda f: -len(f["cells"]))
        if t:
            rng.shuffle(order)
        ok = True
        for f in order:
            placed = None
            def room(g, cs):              # it fits there, and the grid keeps its cellars' squares
                return (not (set(cs) & g["occ"].keys())
                        and ROWS * COLS - len(g["occ"]) - len(cs) >= need(g["des"] + [(f["name"], f["cls"], cs)]))
            for g in grids:
                if f["block"] in g["blocks"] and room(g, f["cells"]):
                    placed = (g, f["cells"])
                    break
            if placed is None and len(grids) < 4:
                g = {"blocks": set(), "occ": {}, "des": []}
                g["blocks"].add(f["block"])
                grids.append(g)
                placed = (g, f["cells"])
            if placed is None:
                offs = [(dr, dc) for dr in range(-7, 8) for dc in range(-15, 16)]
                rng.shuffle(offs)
                offs.sort(key=lambda o: abs(o[0]) + abs(o[1]))
                for g in sorted(grids, key=lambda g: len(g["occ"])):
                    for dr, dc in offs:
                        cs = _shift(f["cells"], dr, dc)
                        if cs is not None and room(g, cs):
                            placed = (g, cs)
                            break
                    if placed:
                        break
            if placed is None:
                ok = False
                break
            g, cs = placed
            for c in cs:
                g["occ"][c] = f["name"]
            g["des"].append((f["name"], f["cls"], cs))
        if ok and all(ROWS * COLS - len(g["occ"]) >= need(g["des"]) for g in grids):
            return grids
    return None


def _grids_out(grids):
    out = {}
    for gi, g in enumerate(grids, 1):
        letters = {nm: LETTERS[i] for i, (nm, _, _) in enumerate(g["des"])}
        rows = ["".join(letters[g["occ"][r * COLS + c]] if r * COLS + c in g["occ"] else "."
                        for c in range(COLS)) for r in range(ROWS)]
        out[gi] = {"rows": rows, "names": {letters[nm]: nm for nm, _, _ in g["des"]},
                   "classes": {nm: (cls,) for nm, cls, _ in g["des"]}}
    for gi in range(len(grids) + 1, 5):                     # (unused grids: empty)
        out[gi] = {"rows": ["." * COLS] * ROWS, "names": {}, "classes": {}}
    return out


def build_set(which, seed):
    """The page's dungeon set: 1q / 2q / 3q / 4q / shapes / random (four grids) / mixed. None: LoL's own maps
    (grids.txt)."""
    rng = random.Random(seed)
    if which == "random":
        return random_grids_set(rng)
    if which == "lol":                    # grid 2's place: grid 2, 8 or 9 (a third each); grid 3's: 3 or 7 (half)
        swap2, swap3 = rng.choice((0, 8, 9)), rng.random() < 0.5     # (owner, 2026-11-24)
        return lol_alt_set(swap2, swap3) if swap2 or swap3 else None
    if which == "shapes":
        return shapes_set(seed)
    if which in ("1q", "2q", "3q", "4q"):
        return quest_set(which, rng)
    import lol_fixed
    if which == "mixed" and lol_fixed.FIXED:   # (1.0: seeded's Mixed; unseeded keeps the old one)
        return mixed_quests_set(rng)
    import lol_quests
    lol = _lol_pool()
    for attempt in range(50):
        fps, used = [], set()
        srcs = {lv: (rng.choice(SOURCES) if which == "mixed" else which) for lv in range(1, 10)}
        quests = {q: lol_quests.footprints(q) for q in set(srcs.values()) if q in ("1q", "2q", "3q", "4q")}
        ok = True
        for lv in range(1, 10):
            cls, src = f"L{lv}", srcs[lv]
            if src in quests:
                block, cells = quests[src][lv]
                fps.append(dict(name=f"{src.upper()} L{lv}", cls=cls, block=f"{src}:{block}", cells=cells))
            elif src == "lol":
                pool = LOL_NINES if lv == 9 else LOL_LEVELS
                can = [d for d in lol if cls in d[3] and d[0] in pool and d[0] not in used]
                if not can:
                    ok = False
                    break
                nm, cells, block, _ = rng.choice(can)
                used.add(nm)
                fps.append(dict(name=nm, cls=cls, block=block, cells=cells))
            else:
                lo, hi = RANGES[LEVEL_RANGE[cls]]
                fps.append(dict(name=f"Shape L{lv}", cls=cls, block=f"shape:{lv}",
                                cells=_fresh_shape(rng.randint(lo, min(hi, 40)), rng)))
        if not ok:
            continue
        # shrines: LoL's shrine designs, or (Shapes, or Mixed's coin) a small random shape
        for sh in SHRINES:
            if which == "mixed" and rng.random() < 0.5:
                fps.append(dict(name=f"Shape {sh}", cls=sh, block=f"shape:{sh}",
                                cells=_fresh_shape(rng.randint(12, 14), rng)))
                continue
            can = [d for d in lol if sh in d[3] and d[0] in LOL_SHRINES and d[0] not in used]
            nm, cells, block, _ = rng.choice(can)
            used.add(nm)
            fps.append(dict(name=nm, cls=sh, block=block, cells=cells))
        grids = pack(fps, rng)
        if grids is not None:
            return _grids_out(grids)
    raise RuntimeError(f"couldn't fit the {which} set's dungeons on four grids")


# --- quest sets: the quest's two blocks as they are, and two LoL grids for the shrines (owner, 2026-11-24) ---

EXTRA_NAMES = {7: {"H": "Hero", "D": "Hellhound"},
               8: {"T": "Broken Reticle", "B": "Bomb", "P": "Candle", "R": "Guillotine", "G": "Bird", "Y": "Ladle"},
               9: {"R": "Notes", "G": "Question Mark", "B": "Pyramids", "P": "Heart", "T": "Bull", "Y": "Periscope"}}
# grid 7's levels (owner, 2026-11-24): the Hero 6-9, the Hellhound 7-9
EXTRA_CLASSES = {"Hero": ("L6", "L7", "L8", "L9"), "Hellhound": ("L7", "L8", "L9")}
# grid 8's (no levels given: by size, as LoL's own designs; its 12 free squares hold the stairs this allows)
_S = ("SA", "SB", "SC", "SD")
EXTRA_CLASSES.update({"Bomb": tuple(f"L{n}" for n in range(5, 9)), "Candle": tuple(f"L{n}" for n in range(4, 9)),   # (owner)
                      "Guillotine": tuple(f"L{n}" for n in range(1, 6)) + _S,              # (owner)
                      "Bird": tuple(f"L{n}" for n in range(1, 6)) + _S,                    # (owner)
                      "Broken Reticle": ("L1", "L2", "L3") + _S, "Ladle": ("L1", "L2", "L3") + _S,   # (Broken Reticle: four
                      # pieces, too few rooms for levels 4-6's boss rooms; tried in lol_gen)
                      # grid 9's (by size too; its 13 free squares hold their stairs)
                      "Heart": tuple(f"L{n}" for n in range(1, 7)), "Pyramids": tuple(f"L{n}" for n in range(4, 9)),
                      "Bull": tuple(f"L{n}" for n in range(1, 6)) + _S,                    # (owner: Heart..Bull)
                      "Notes": tuple(f"L{n}" for n in range(1, 7)) + _S,
                      "Periscope": tuple(f"L{n}" for n in range(1, 7)) + _S,
                      "Question Mark": _S})                # (ten rooms in four pieces: only a shrine generates)
SHRINE_GRIDS = (1, 2, 3, 4, 8, 9)       # (a quest set's shrine grids: grid 7 has no shrine-sized design)


def lol_grids():
    """LoL's grids 1-4 and 7-9, whole: {grid: {"rows", "des": {name: cells}, "hidden": {name: cells}}}."""
    import os
    import lol_genload as GL
    import lolpaths
    ds, _ = GL.lol_designs()
    out = {}
    for gi, k, nm, cells, hid in ds:
        g = out.setdefault(gi, {"des": {}, "hidden": {}})
        g["des"][nm] = cells
        if hid:
            g["hidden"][nm] = hid
    for gi in out:
        occ = {c: nm for nm, cs in out[gi]["des"].items() for c in cs}
        out[gi]["occ"] = occ
    txt = open(os.path.join(lolpaths.LOL, "v2_grids", "grids_extra.txt")).read().split("\n\n")[1:]
    for gi, blk in zip((7, 8, 9), txt):
        rows = [l for l in blk.split("\n") if len(l) == COLS]
        g = {"des": {}, "hidden": {}, "occ": {}}
        for r in range(ROWS):
            for c in range(COLS):
                ch = rows[r][c]
                if ch == ".":
                    continue
                nm = EXTRA_NAMES[gi][ch.upper()]
                g["des"].setdefault(nm, []).append(r * COLS + c)
                g["occ"][r * COLS + c] = nm
                if ch.islower():
                    g["hidden"].setdefault(nm, []).append(r * COLS + c)
        out[gi] = g
    return out


def quest_set(quest, rng):
    """1Q-4Q: the quest's blocks 1-6 and 7-9 as they are (levels 1-9), and two LoL grids picked at random (of six),
    whose designs of 12-20 rooms give the four shrines (any four of them)."""
    import lol_quests
    fp = lol_quests.footprints(quest)
    qr = lol_quests.rules(quest)
    lol = lol_grids()
    lo, hi = RANGES["SH"]
    while True:
        pair = rng.sample([g for g in sorted(lol) if g in SHRINE_GRIDS], 2)
        cand = [(gi, nm) for gi in pair for nm, cs in sorted(lol[gi]["des"].items()) if lo <= len(cs) <= hi
                and map_ok(cs)]
        if len(cand) < 4:
            continue
        pick = rng.sample(cand, 4)
        break                          # (the unused designs leave their grids: room for any cellars)
    shrines = dict(zip(pick, SHRINES))
    out = {}
    for gi, (block, lvs) in enumerate((("1-6", range(1, 7)), ("7-9", range(7, 10))), 1):
        out[gi] = _quest_block(quest, fp, qr, block, lvs)
    _lol_shrine_grids(out, lol, pair, shrines)
    return out


def _quest_block(quest, fp, qr, block, lvs):
    """A quest's block (1-6 or 7-9) as it is: its levels, their stair rules (fewer when the block can't hold them)."""
    if True:
        names = {LETTERS[i]: f"{quest.upper()} L{lv}" for i, lv in enumerate(lvs)}
        occ = {c: LETTERS[i] for i, lv in enumerate(lvs) for c in fp[lv][1]}
        rows = ["".join(occ.get(r * COLS + c, ".") for c in range(COLS)) for r in range(ROWS)]
        rl = {f"{quest.upper()} L{lv}": list(qr[lv]) for lv in lvs}
        # the quest's stairs, when its block can't hold them all: fewer extra transports (the most first), then items
        free = sum(ch == "." for r in rows for ch in r)
        def total():
            return sum(sum(cellar_need(f"L{lv}", fp[lv][1], rl[f"{quest.upper()} L{lv}"])) for lv in lvs)
        while total() > free:
            nm = max(rl, key=lambda n: (rl[n][1] - (len(set(__import__("lol_gen").pieces(set(fp[int(n[-1])][1]))
                                                              .values())) - 1), rl[n][0]))
            if rl[nm][1] > 0 and cellar_need(f"L{nm[-1]}", fp[int(nm[-1])][1], rl[nm])[1] > \
                    len(set(__import__("lol_gen").pieces(set(fp[int(nm[-1])][1])).values())) - 1:
                rl[nm][1] -= 1
            elif rl[nm][0] > 0 and nm[-1] != "9":
                rl[nm][0] -= 1
            else:
                raise RuntimeError(f"{quest} block {block}: no room for its stairs")
        return {"rows": rows, "names": names,
                "classes": {f"{quest.upper()} L{lv}": (f"L{lv}",) for lv in lvs}, "hidden": {},
                "rules": {n: tuple(r) for n, r in rl.items()}}


def _lol_shrine_grids(out, lol, pair, shrines):
    """Grids 3 and 4: the two LoL grids whose designs give the four shrines."""
    for gi, src in zip((3, 4), pair):
        g = lol[src]
        used = sorted(nm for (g2, nm) in shrines if g2 == src)       # (owner: a design not used on a grid can
        letters = {nm: LETTERS[i] for i, nm in enumerate(used)}       # give up its squares for stairs)
        rows = ["".join(letters[g["occ"][r * COLS + c]] if g["occ"].get(r * COLS + c) in letters else "."
                        for c in range(COLS)) for r in range(ROWS)]
        out[gi] = {"rows": rows, "names": {v: k for k, v in letters.items()},
                   "classes": {nm: (shrines[(src, nm)],) for nm in used},
                   "hidden": {nm: h for nm, h in g["hidden"].items() if nm in letters}}


def _lol_shrine_pair(lol, rng):
    """(quest_set's draw) two LoL grids and four of their 12-20 room designs for the shrines."""
    lo, hi = RANGES["SH"]
    while True:
        pair = rng.sample([g for g in sorted(lol) if g in SHRINE_GRIDS], 2)
        cand = [(gi, nm) for gi in pair for nm, cs in sorted(lol[gi]["des"].items()) if lo <= len(cs) <= hi
                and map_ok(cs)]
        if len(cand) < 4:
            continue
        return pair, dict(zip(rng.sample(cand, 4), SHRINES))


def mixed_quests_set(rng):
    """(1.0, seeded; owner 2026-11-28) Mixed: one quest's levels 1-6 block and another's 7-9 block, as they are (each
    level its quest's own). The shrines' two grids: each either a LoL grid (a quest set's six) or the 1-6 block of a
    quest the levels didn't take; the four shrines are any four of both maps' designs (a LoL grid's of 12-20 rooms, a
    quest block's levels 1-6). The designs not taken leave their grids."""
    import lol_quests
    qs = ["1q", "2q", "3q", "4q"]
    a = rng.choice(qs)
    b = rng.choice([q for q in qs if q != a])
    out = {}
    for gi, (q, block, lvs) in enumerate(((a, "1-6", range(1, 7)), (b, "7-9", range(7, 10))), 1):
        out[gi] = _quest_block(q, lol_quests.footprints(q), lol_quests.rules(q), block, lvs)
    lol = lol_grids()
    lo, hi = RANGES["SH"]
    while True:
        lgrids = [g for g in sorted(lol) if g in SHRINE_GRIDS]
        quests = [q for q in qs if q not in (a, b)]
        slots = []
        for _ in range(2):
            if quests and (not lgrids or rng.random() < 0.5):
                q = rng.choice(quests); quests.remove(q)
                fp = lol_quests.footprints(q)
                slots.append(("q", q, {f"{q.upper()} L{lv}": fp[lv][1] for lv in range(1, 7)}))
            else:
                g = rng.choice(lgrids); lgrids.remove(g)
                slots.append(("lol", g, {nm: cs for nm, cs in sorted(lol[g]["des"].items())
                                         if lo <= len(cs) <= hi and map_ok(cs)}))
        cand = [(i, nm) for i, (_, _, des) in enumerate(slots) for nm in des]
        if len(cand) >= 4:
            break
    shrines = dict(zip(rng.sample(cand, 4), SHRINES))
    for i, (kind, src, des) in enumerate(slots):
        used = sorted(nm for (j, nm) in shrines if j == i)
        letters = {nm: LETTERS[k] for k, nm in enumerate(used)}
        occ = {c: letters[nm] for nm in used for c in des[nm]}
        rows = ["".join(occ.get(r * COLS + c, ".") for c in range(COLS)) for r in range(ROWS)]
        hid = {nm: h for nm, h in lol[src]["hidden"].items() if nm in letters} if kind == "lol" else {}
        out[3 + i] = {"rows": rows, "names": {v: k for k, v in letters.items()},
                      "classes": {nm: (shrines[(i, nm)],) for nm in used}, "hidden": hid}
    return out


# --- Random: any four grids (owner, 2026-11-24) ---
# The pool: LoL's grids 1-9, the quests' blocks (1Q-4Q, levels 1-6 and 7-9: 8 grids) and a grid of random shapes.
# Four are drawn; levels 1-9 and the four shrines are dealt to their designs: LoL's designs by their own classes, a
# quest's or a random shape by its size (any level its room count fits: classes_for; a quest level keeps its stair
# rules). Designs no level takes leave their grid (their squares hold cellars). A draw whose designs can't take every
# level, or whose grids can't hold their cellars, is drawn again.
NEEDED = ("L9", "L8", "L7", "L6", "L5", "L4", "L3", "L2", "L1", "SA", "SB", "SC", "SD")


def _quest_grids():
    import lol_quests
    out = []
    for q in ("1q", "2q", "3q", "4q"):
        fp, qr = lol_quests.footprints(q), lol_quests.rules(q)
        for block, lvs in (("1-6", range(1, 7)), ("7-9", range(7, 10))):
            des, rules, cls = {}, {}, {}
            for lv in lvs:
                nm = f"{q.upper()} L{lv}"
                des[nm] = sorted(fp[lv][1])
                rules[nm] = tuple(qr[lv])
                cls[nm] = classes_for(len(des[nm])) or (f"L{lv}",)
            out.append({"src": f"{q}:{block}", "des": des, "hidden": {}, "rules": rules, "cls": cls})
    return out


def _shape_grid(rng):
    """One grid of random shapes, as one of the Random shapes set's four (its sizes and count)."""
    while True:
        sizes, pools = plan_sizes(rng)
        gi = rng.choice((1, 2, 3, 4))
        grid = make_grid(sizes[gi], rng, pools[gi], tries=200)
        if grid is None:
            continue
        des = {}
        for i, n in enumerate(sizes[gi]):
            des[f"Shape {i + 1}"] = [c for c in range(ROWS * COLS) if grid[c] == i]
        return {"src": "shapes", "des": des, "hidden": {}, "rules": {},
                "cls": {nm: tuple(c for c in classes_for(len(cs)) if _pieces(cs) == 1 or c not in SHRINES)
                        for nm, cs in des.items()}}       # (shrines never in pieces)


def _deal(cands, rng):
    """cands: {name: classes} -> {class: name} for every NEEDED class (random order, augmenting paths), or None."""
    who = {}
    names = list(cands)

    def try_cls(cls, seen):
        opts = [nm for nm in names if cls in cands[nm] and nm not in seen]
        rng.shuffle(opts)
        for nm in opts:
            seen.add(nm)
            if nm not in who or try_cls(who[nm], seen):
                who[nm] = cls
                return True
        return False
    for cls in NEEDED:
        if not try_cls(cls, set()):
            return None
    return {cls: nm for nm, cls in who.items()}


_CAN = {}


def _can_be(nm, cls, g):
    """Can design nm (of grid g) be level / shrine cls? Three of its first 100 tries make one (make_variants takes
    three in 400)."""
    import lol_gen as G
    cells = g["des"][nm]
    key = (tuple(cells), cls, nm)
    if key not in _CAN:
        r = g["rules"].get(nm) if cls == "L" + nm.rsplit("L", 1)[-1] else None
        rule = (quest_counts(cls, r) + tuple(r[2:])) if r else None
        rng, ok = random.Random(sum(cells) * 31 + NEEDED.index(cls)), 0
        free = list(range(128, 140))
        for _ in range(100):
            try:
                G.generate(cells, cls, rng, free, free, g["hidden"].get(nm, ()), None, rule)
                ok += 1
                if ok == 3:
                    break
            except (G.Fail, IndexError, KeyError):
                pass
        _CAN[key] = ok == 3
    return _CAN[key]


CHAOS_BIG = 25                          # (Chaos: the fewest rooms levels 7-9 take)


def random_grids_set(rng):
    import lol_genload as GL
    lol = lol_grids()
    pool = []
    for gi in sorted(lol):
        g = lol[gi]
        pool.append({"src": f"lol:{gi}", "des": g["des"], "hidden": g["hidden"], "rules": {},
                     "cls": {nm: tuple(EXTRA_CLASSES.get(nm) or (GL.classes_of(nm) if gi <= 4 else
                                                                   classes_for(len(cs))))
                             for nm, cs in g["des"].items()}})
    pool += _quest_grids()
    pool.append("shapes")
    for attempt in range(500):
        pick = [p if p != "shapes" else _shape_grid(rng) for p in rng.sample(pool, 4)]
        # Chaos (owner, 2026-11-26): any design can be any level or shrine, whatever its shape or size, but levels 7-9
        # take 25 rooms or more
        cands = {nm: [c for c in NEEDED if c not in ("L7", "L8", "L9") or len(g["des"][nm]) >= CHAOS_BIG]
                 for g in pick for nm in g["des"]}
        for _ in range(40):               # (Chaos: a design that can't be the level it was dealt: deal again)
            got = _deal(cands, rng)
            if got is None:
                break
            bad = [(c, nm) for c, nm in got.items()
                   if not _can_be(nm, c, next(g for g in pick if nm in g["des"]))]
            if not bad:
                break
            for c, nm in bad:
                cands[nm] = [x for x in cands[nm] if x != c]
        else:
            got = None
        if got is None:
            continue
        cls_of = {nm: cls for cls, nm in got.items()}
        out, ok = {}, True
        for gi, g in enumerate(pick, 1):
            used = sorted(nm for nm in g["des"] if nm in cls_of)
            letters = {nm: LETTERS[i] for i, nm in enumerate(used)}
            occ = {c: nm for nm in used for c in g["des"][nm]}
            rows = ["".join(letters[occ[r * COLS + c]] if r * COLS + c in occ else "." for c in range(COLS))
                    for r in range(ROWS)]
            # a quest level's own stair rules only as its own level (as another level: LoL's counts for it)
            rules = {nm: list(g["rules"][nm]) for nm in used
                     if nm in g["rules"] and cls_of[nm] == "L" + nm.rsplit("L", 1)[1]}
            free = sum(ch == "." for r in rows for ch in r)
            def need_of(nm):
                return cellar_need(cls_of[nm], g["des"][nm], rules.get(nm))
            def total():                    # (lol_genload.cellar_alloc: item cellars each, transports shared)
                ns = [need_of(nm) for nm in used]
                return sum(i for i, t in ns) + max([t for i, t in ns] or [0])
            while total() > free:           # a quest level's stairs, as quest_set trims them
                rl = [nm for nm in rules if rules[nm][1] > 0 or (rules[nm][0] > 0 and cls_of[nm] != "L9")]
                if not rl:
                    break
                nm = max(rl, key=lambda n: (rules[n][1], rules[n][0]))
                if rules[nm][1] > 0:
                    rules[nm][1] -= 1
                else:
                    rules[nm][0] -= 1
            if total() > free:
                ok = False
                break
            out[gi] = {"rows": rows, "names": {v: k for k, v in letters.items()},
                       "classes": {nm: (cls_of[nm],) for nm in used},
                       "hidden": {nm: h for nm, h in g["hidden"].items() if nm in letters},
                       "rules": {nm: tuple(r) for nm, r in rules.items()}}
        if ok:
            return out
    raise RuntimeError("Chaos: no four grids took every level")
