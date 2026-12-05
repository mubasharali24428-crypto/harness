"""Batch 10 N4 draft: discussion mention leakage, tombstone/moderation, retention and search.

Run from the snapshot's section4/tests/unit/ with the section4 venv and PYTHONPATH
pointing at the snapshot. Uses test_discussion_support.env (real migrations, fake
notify module). Findings stay in this draft / the hand-back.
"""

import asyncio
import json

from harness_orchestrator import discussion
from tests.unit.test_discussion_support import P, base, env, err  # noqa: F401

GUIDE = {"action": "send_as_guidance", "expectedVersion": 1}
URL = lambda scope, sid: base(scope, sid)  # noqa: E731


def notified_ids(env_):
    return sorted(n["user_id"] for n in env_.notified)


# ---------------------------------------------------------------- a: mention existence

def test_mention_of_viewer_without_scope_access_is_dropped_and_counted(env):
    """CURRENT BEHAVIOR: a team viewer who cannot see a private session is an ignored mention."""
    out = env.post("lead", "session", "spriv", "private note", mentions=["view"])
    assert out["mentions"] == [] and out["ignoredMentions"] == 1
    assert env.notified == []
    # The author's own response echoes their own text; the notification side channel does not.
    blob = json.dumps(env.notified, default=str)
    assert "private note" not in blob and "SECRET TITLE" not in blob


def test_mention_of_removed_member_is_dropped_after_membership_row_is_deleted(env):
    """CURRENT BEHAVIOR: deleting the team_members row makes a former member an ignored mention."""
    env.x("DELETE FROM team_members WHERE user_id = 'eng2'")
    out = env.post("lead", "run", "r1", "ping", mentions=["eng2", "eng3"])
    assert [m["userId"] for m in out["mentions"]] == ["eng3"]
    assert out["ignoredMentions"] == 1
    assert notified_ids(env) == ["eng3"]
    assert "ping" not in json.dumps(env.notified, default=str)


def test_mention_of_cross_team_user_still_counts_as_ignored(env):
    """CURRENT BEHAVIOR: a foreign-team id and an unknown id are indistinguishable in the response."""
    cross = env.post("lead", "run", "r1", "x", mentions=["evil2"])
    env.notified.clear()
    unknown = env.post("lead", "run", "r1", "x", mentions=["ghost"])
    assert cross["mentions"] == unknown["mentions"] == []
    assert cross["ignoredMentions"] == unknown["ignoredMentions"] == 1
    assert env.notified == []


# ---------------------------------------------------------------- b: tombstone then action

def test_tombstone_then_edit_react_promote_are_all_refused(env):
    """CURRENT BEHAVIOR: a tombstoned comment can be neither edited, reacted to, nor promoted."""
    cid = env.post("eng2", "run", "r1", "to be removed")["id"]
    assert env.as_("eng2").delete(f"{URL('run', 'r1')}/{cid}").json()["state"] == "deleted"
    err(env.as_("eng2").patch(f"{URL('run', 'r1')}/{cid}",
                              json={"body": "zombie", "expectedVersion": 1}),
        409, "COMMENT_UNAVAILABLE")
    err(env.as_("eng2").post(f"{URL('run', 'r1')}/{cid}/reactions",
                             json={"reaction": "heart"}), 409, "COMMENT_UNAVAILABLE")
    err(env.as_("lead").post(f"{URL('run', 'r1')}/{cid}/promote", json=GUIDE),
        409, "COMMENT_UNAVAILABLE")
    assert env.q("SELECT 1 FROM comment_promotions") == []


# ---------------------------------------------------------------- c: moderation edges

def test_non_moderator_cannot_moderate_and_moderator_can_moderate_own_comment(env):
    """CURRENT BEHAVIOR: the admin gate refuses engineers; the admin may moderate their own comment."""
    other = env.post("eng2", "run", "r1", "from engineer")["id"]
    err(env.as_("eng2").post(f"{URL('run', 'r1')}/{other}/moderate",
                             json={"action": "hide", "reason": "because"}), 403, "ROLE_DENIED")
    mine = env.post("boss", "run", "r1", "from moderator")["id"]
    r = env.as_("boss").post(f"{URL('run', 'r1')}/{mine}/moderate",
                             json={"action": "hide", "reason": "self hidden"})
    assert r.status_code == 200 and r.json()["state"] == "hidden"
    assert env.q("SELECT moderated_by, moderation_reason FROM comments WHERE id=:i", i=mine)[0].moderated_by == "boss"


def test_double_moderation_is_idempotent_for_hide_but_deleted_is_terminal(env):
    """CURRENT BEHAVIOR: a repeated hide is changed:false; restore after delete is COMMENT_DELETED."""
    cid = env.post("eng2", "run", "r1", "spam")["id"]
    url = f"{URL('run', 'r1')}/{cid}/moderate"
    first = env.as_("boss").post(url, json={"action": "hide", "reason": "off topic"}).json()
    second = env.as_("boss").post(url, json={"action": "hide", "reason": "off topic"}).json()
    assert first["changed"] is True and second["changed"] is False
    assert env.as_("boss").post(url, json={"action": "delete", "reason": "abuse"}).json()["state"] == "deleted"
    err(env.as_("boss").post(url, json={"action": "restore", "reason": "undo me"}),
        409, "COMMENT_DELETED")


# ---------------------------------------------------------------- d: retention purge

def test_purge_cutoff_is_strict_and_batch_smaller_than_row_count(env):
    """CURRENT BEHAVIOR: created_at < cutoff is strict; one purge call handles at most batch rows."""
    ids = [env.post("lead", "run", "r1", f"old {i}")["id"] for i in range(3)]
    env.as_("boss").put(f"{P}/discussion-settings", json={"retentionDays": 1})
    env.tick(days=1, seconds=-1)
    assert asyncio.run(discussion.purge_expired(env.factory)) == 0
    env.tick(seconds=2)
    assert asyncio.run(discussion.purge_expired(env.factory, batch=1)) == 1
    assert asyncio.run(discussion.purge_expired(env.factory, batch=1)) == 1
    assert asyncio.run(discussion.purge_expired(env.factory, batch=1)) == 1
    assert asyncio.run(discussion.purge_expired(env.factory, batch=1)) == 0
    rows = [r for r in env.q("SELECT id, body, purged_at FROM comments") if r.id in ids]
    assert all(r.body == "" and r.purged_at is not None for r in rows)
    assert len(env.audit("comment.purged")) == 3


# ---------------------------------------------------------------- e: search LIKE escapes

def test_search_escapes_like_metacharacters_and_keeps_quotes_literal(env):
    """CURRENT BEHAVIOR: % and _ are literal search characters; quotes are ordinary text."""
    pct = env.post("lead", "run", "r1", "Needle One 100% done")["id"]
    literal = env.post("lead", "run", "r1", "a_b literal")["id"]
    env.post("lead", "run", "r1", 'axb other')
    quoted = env.post("lead", "run", "r1", 'say "hi" quietly')["id"]

    def found(q):
        r = env.as_("eng2").get(f"{P}/discussions/search", params={"q": q})
        assert r.status_code == 200, r.text
        return {x["commentId"] for x in r.json()["results"]}

    assert found("100%") == {pct}
    assert found("a_b") == {literal}
    assert found('"hi"') == {quoted}
    assert found("needle") == {pct}


def test_oversized_search_query_is_a_stable_422(env):
    """CURRENT BEHAVIOR: a 10k-character query is refused by the body/query bound, not a 500."""
    r = env.as_("eng2").get(f"{P}/discussions/search", params={"q": "x" * 10000})
    assert r.status_code == 422
