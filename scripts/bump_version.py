"""Bump Legend of Link's version (owner: +0.001 with every change set) everywhere it shows:
the title screen (build/lol/lol_seedcode.py), the page and its file names (web/app.js), the README, and the
?v= on the pages' own scripts and styles (so a browser never mixes a new page with old cached files).
Then rebuild the booklet (its cover shows the version): python3 manual/gen.py.

Usage: python3 scripts/bump_version.py [new version]   (default: the current one + 0.001)"""
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SEED = ROOT / "build/lol/lol_seedcode.py"
cur = re.search(r'^VERSION = "([\w.]+)"', SEED.read_text(), re.M).group(1)


def _next(v):
    """+0.001; an alpha version (owner 2026-12-01: A.001, the /alpha/ page's) counts A.001, A.002, ..."""
    if v.startswith("A."):
        return f"A.{int(v[2:]) + 1:03d}"
    return f"{float(v) + 0.001:.3f}"


new = sys.argv[1] if len(sys.argv) > 1 else _next(cur)
STAGE = "Alpha" if new.startswith("A.") else "Beta"


def sub(path, pattern, repl, count=1):
    p = ROOT / path
    s = p.read_text()
    t, n = re.subn(pattern, repl, s, count=count, flags=re.M)
    assert n, (path, pattern)
    p.write_text(t)


sub("build/lol/lol_seedcode.py", r'^VERSION = "[\w.]+"', f'VERSION = "{new}"')
sub("web/app.js", r'^const VERSION = "[\w.]+";   // \(owner: (?:Beta|Alpha) [\w.]+,', f'const VERSION = "{new}";   // (owner: {STAGE} {new},')
sub("README.md", r"LEGEND OF LINK / (?:BETA|ALPHA) [\w.]+", f"LEGEND OF LINK / {STAGE.upper()} {new}")
for page in ("web/index.html", "web/tracker/index.html"):
    sub(page, r'((?:src|href)="[\w./-]+\.(?:js|css))(\?v=[\w.]+)?"', rf'\1?v={new}"', count=0)
print(f"{cur} -> {new}")
