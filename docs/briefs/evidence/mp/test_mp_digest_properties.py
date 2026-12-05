"""Batch 11 P3 draft: digest injectivity and field-boundary properties.

Hypothesis is not installed in the section4 venv, so a seeded random.Random is used.
Run from the snapshot's section4/tests/unit/ with PYTHONPATH pointing at the snapshot.
"""

import random
import unicodedata

from harness_orchestrator.collab import proposal_digest

SEED = 20261128


def test_5000_seeded_tuples_do_not_collide():
    """Invariant: distinct (action, paths, diff, content) inputs have distinct digests."""
    rng = random.Random(SEED)
    pool = [
        "a", "ab", "a\0b", "a\n", "a\n\n", "src/a", "src/ab", "SRC/A", "é", "é",
        "x|y", "x\"y", "x:y", "x,y", " ", "", "\\", "../a", "a" * 40,
    ]
    seen_tuples, seen_digests = set(), set()
    while len(seen_tuples) < 5000:
        t = (
            rng.choice(["delete", "modify", "a", "a|b"]),
            tuple(sorted(rng.choice(pool) for _ in range(rng.randint(1, 3)))),
            rng.choice(pool) + rng.choice(["", "\n", "\0", "z"]),
            rng.choice(pool + ["", "content"]),
        )
        if t in seen_tuples:
            continue
        seen_tuples.add(t)
        d = proposal_digest(t[0], list(t[1]), t[2], t[3])
        assert d not in seen_digests, f"digest collision for {t!r}"
        seen_digests.add(d)
    assert len(seen_digests) == 5000


def test_field_boundary_shuffles_do_not_collide():
    """Invariant: moving text between action/diff/content fields never yields the same digest."""
    cases = [
        ("a", ["p"], "b\0c", ""),
        ("a\0b", ["p"], "c", ""),
        ("a", ["p", "b"], "c", ""),
        ("a", ["p"], "b", "c"),
        ("a\n", ["p"], "b", ""),
        ("a", ["p"], "\nb", ""),
        ("a", ["bc"], "d", ""),  # with no field separator these two collapse to "abcd"
        ("ab", ["c"], "d", ""),
    ]
    digests = [proposal_digest(a, p, d, c) for a, p, d, c in cases]
    assert len(set(digests)) == len(cases)


def test_path_order_is_ignored_but_duplicates_are_not():
    """Current behavior: paths are sorted for the digest, and duplicates are kept as distinct."""
    base = proposal_digest("delete", ["a", "b"], "d")
    assert base == proposal_digest("delete", ["b", "a"], "d")
    assert base != proposal_digest("delete", ["a", "b", "b"], "d")
    assert base != proposal_digest("delete", ["a", "B"], "d")


def test_empty_content_equals_omitting_content():
    """Current behavior: an absent/empty content field is not hashed at all."""
    assert proposal_digest("delete", ["a"], "d", "") == proposal_digest("delete", ["a"], "d")


def test_unicode_normalization_forms_have_different_digests():
    """Current behavior: NFC and NFD text hash differently (no normalization is applied)."""
    nfc = unicodedata.normalize("NFC", "é")
    nfd = unicodedata.normalize("NFD", "é")
    assert nfc != nfd
    assert proposal_digest("delete", ["a"], nfc) != proposal_digest("delete", ["a"], nfd)


def test_each_field_changes_the_digest_by_one_character():
    """Invariant: a one-character change to any of the four fields changes the digest."""
    base = ("delete", ["src/a"], "diff", "content")
    variants = [
        ("deletf", ["src/a"], "diff", "content"),
        ("delete", ["src/b"], "diff", "content"),
        ("delete", ["src/a"], "difi", "content"),
        ("delete", ["src/a"], "diff", "contentx"),
    ]
    root = proposal_digest(*base)
    assert len({root, *(proposal_digest(*v) for v in variants)}) == 5
