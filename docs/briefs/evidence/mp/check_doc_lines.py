"""Stdlib checker: for each v3 row, print the cited doc line and flag rows whose claim words
are absent from it. Run from the repo root: python3 docs/briefs/evidence/mp/check_doc_lines.py.
"""

import re
from pathlib import Path

REPO = Path(__file__).resolve().parents[4]
V3 = REPO / "docs/briefs/evidence/mp/docs-vs-code-v3-2026-11-29.md"
STOP = set("the a an and or of to is are for on in with that this be as by from it its not no "
           "only can if then than at their there them has have had".split())


def words(s):
    return {w for w in re.findall(r"[a-z0-9_-]{4,}", s.lower()) if w not in STOP}


def score(claim, line):
    w = words(claim)
    return len(w & words(line)) / len(w) if w else 1.0


rows = []
for line in V3.read_text().splitlines():
    if not line.startswith("| docs/"):
        continue
    cells = [c.strip() for c in line.strip("|").split("|")]
    doc, cited, claim, cls = cells[0], cells[1], cells[2], cells[3]
    m = re.match(r"(\d+)", cited)
    rows.append((doc, int(m.group(1)) if m else None, claim, cls))

off = []
for doc, cited, claim, cls in rows:
    path = REPO / doc
    lines = path.read_text().splitlines()
    actual = lines[cited - 1] if cited and cited <= len(lines) else ""
    s = score(claim, actual)
    if s < 0.34:
        best = max(((score(claim, l), i + 1, l) for i, l in enumerate(lines)), key=lambda x: x[0])
        off.append((doc, cited, best[1], round(s, 2), round(best[0], 2), claim, actual.strip(), best[2].strip()))

print(f"rows={len(rows)} off={len(off)} ({len(off)/len(rows):.1%})")
from collections import Counter
print("delta histogram:", Counter(b - c for _, c, b, *_ in off).most_common())
for doc, cited, best, s, bs, claim, actual, bestline in off:
    print(f"OFF {doc}:{cited} s={s} best={best} s={bs} | {claim[:70]}")
    print(f"   cited: {actual[:110]}")
    print(f"   best : {bestline[:110]}")
