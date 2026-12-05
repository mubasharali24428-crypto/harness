"""v4 error-code extractor (read-only evidence, pin 9fdf62b5).

Reads every observed raise/dict shape, keeps v3 as a subset, and prints the diff.
No production code is imported or edited.  Run with the section1 venv:
  PYTHONPATH=<snapshot>/contracts/src:<snapshot>/section1/src:<snapshot>/section4/src \
    section1/.venv/bin/python docs/briefs/evidence/mp/extract_codes_ast_v4.py [--json PATH]
"""
import ast, json, os, re, sys
from collections import Counter, defaultdict
from pathlib import Path

S = Path(os.environ.get("HY4_SNAP", "/private/tmp/hy4-b20/y2"))
DIRS = [S / "section1/src", S / "section4/src", S / "section5/src", S / "contracts/src"]
V3_DIRS = [S / "section4/src/harness_orchestrator", S / "section1/src/harness_identity"]
CODE = re.compile(r"^[A-Z][A-Z0-9_]{3,}$")


def name(n):
    f = n.func
    return f.id if isinstance(f, ast.Name) else f.attr if isinstance(f, ast.Attribute) else None


def sl(v):
    return v.value if isinstance(v, ast.Constant) and isinstance(v.value, str) and CODE.match(v.value) else None


def cs(v):
    return v.value if isinstance(v, ast.Constant) and isinstance(v.value, str) else None


def desc(v):
    if sl(v):
        return "literal"
    if isinstance(v, ast.Name):
        return "Name"
    if isinstance(v, ast.Subscript):
        return "Subscript"
    if isinstance(v, ast.Attribute):
        return "Attribute"
    if isinstance(v, ast.JoinedStr):
        return "fstring"
    return type(v).__name__


def parse(p):
    return ast.parse(p.read_text())


# ---- v3 algorithm, reproduced verbatim in behaviour (subset guarantee) ----
def extract_v3():
    files = sorted(p for d in V3_DIRS for p in d.glob("*.py"))
    known = set()
    for p in files:
        for n in ast.walk(parse(p)):
            if isinstance(n, ast.Call):
                nm = name(n)
                if nm and any(sl(a) for a in n.args[:3]):
                    known.add(nm)
                for kw in n.keywords:
                    if kw.arg == "code" and sl(kw.value):
                        known.add(nm)
    sites = {}
    for p in files:
        tree = parse(p)
        for n in ast.walk(tree):
            if isinstance(n, ast.Call):
                nm = name(n)
                if nm not in known:
                    continue
                c = st = None
                for i, a in enumerate(n.args[:3]):
                    if sl(a):
                        c, st = sl(a), "CALL_ARG%d:%s" % (i, nm)
                for kw in n.keywords:
                    if kw.arg == "code" and sl(kw.value):
                        c, st = sl(kw.value), "CALL_KW:%s" % nm
                if c:
                    sites.setdefault(c, []).append((p.name, n.lineno, nm, st or "CALL"))
            if isinstance(n, ast.Dict):
                for k, v in zip(n.keys, n.values):
                    if sl(k) == "ERROR" and isinstance(v, ast.Dict):
                        for k2, v2 in zip(v.keys, v.values):
                            if sl(k2) == "code" and sl(v2):
                                sites.setdefault(sl(v2), []).append(
                                    (p.name, n.lineno, "error.code-literal", "DICT"))
            if isinstance(n, ast.Assign):
                vals = n.value.elts if isinstance(n.value, ast.Tuple) else [n.value]
                for t in n.targets:
                    if isinstance(t, ast.Name) and CODE.match(t.id) and sl(vals[0]):
                        sites.setdefault(sl(vals[0]), []).append(
                            (p.name, n.lineno, "const " + t.id, "CONST_ASSIGN"))
                    if len(n.targets) == 1 and isinstance(n.targets[0], ast.Tuple):
                        for i, t in enumerate(n.targets[0].elts):
                            if isinstance(t, ast.Name) and t.id == "code" and i < len(vals) and sl(vals[i]):
                                sites.setdefault(sl(vals[i]), []).append(
                                    (p.name, n.lineno, "tuple assign", "TUPLE_ASSIGN"))
    return sites, known


# ---- v4: every shape, across section1/4/5 + contracts ----
def extract_v4():
    files = sorted(p for d in DIRS for p in d.rglob("*.py"))
    sites = defaultdict(list)
    v3sites, v3known = extract_v3()
    for c, rows in v3sites.items():
        for row in rows:
            sites[c].append((row[0], row[1], row[2], row[3], "v3"))
    for p in files:
        tree = parse(p)
        rel = str(p.relative_to(S))
        for n in ast.walk(tree):
            if isinstance(n, ast.Dict):
                keys = set(cs(k) for k in n.keys if cs(k))
                for k, v in zip(n.keys, n.values):
                    if cs(k) == "error" and isinstance(v, ast.Dict):
                        for k2, v2 in zip(v.keys, v.values):
                            if cs(k2) != "code":
                                continue
                            c = sl(v2)
                            sh = "DICT_LITERAL" if c else "DICT_" + desc(v2)
                            sites[c or ("<" + desc(v2) + ">")].append(
                                (rel, k2.lineno, "error.code", sh, "v4-dict"))
                    elif cs(k) == "code" and "error" not in keys:
                        c = sl(v)
                        sh = "DICT_LITERAL_BARE" if c else "DICT_BARE_" + desc(v)
                        sites[c or ("<" + desc(v) + ">")].append(
                            (rel, k.lineno, "bare.code", sh, "v4-dict"))
            if isinstance(n, ast.Call):
                nm = name(n)
                if not nm:
                    continue
                for i, a in enumerate(n.args[:3]):
                    c = sl(a)
                    if c:
                        sites[c].append((rel, a.lineno, nm, "CALL_ARG%d:%s" % (i, nm), "v4-call"))
                for kw in n.keywords:
                    c = sl(kw.value)
                    if kw.arg == "code" and c:
                        sites[c].append((rel, kw.value.lineno, nm, "CALL_KW:%s" % nm, "v4-call"))
            if isinstance(n, ast.Assign):
                vals = n.value.elts if isinstance(n.value, ast.Tuple) else [n.value]
                for t in n.targets:
                    if isinstance(t, ast.Name) and CODE.match(t.id) and sl(vals[0]):
                        sites[sl(vals[0])].append((rel, n.lineno, t.id, "CONST_ASSIGN", "v4-assign"))
                    if isinstance(t, ast.Tuple):
                        for i, tt in enumerate(t.elts):
                            if isinstance(tt, ast.Name) and i < len(vals) and sl(vals[i]):
                                sites[sl(vals[i])].append((rel, n.lineno, "tuple assign", "TUPLE_ASSIGN", "v4-assign"))
    return sites, v3sites, v3known


# One known site per distinct shape; every one must be present.
KNOWN = [
    ("LOCKED", "section1/src/harness_identity/auth.py", 269, "DICT_LITERAL"),
    ("OWNERSHIP_REQUIRED", "section1/src/harness_identity/app.py", 503, "DICT_LITERAL"),
    ("PLAN_MISMATCH", "section4/src/harness_orchestrator/api.py", 735, "DICT_LITERAL"),
    ("PILOT_NOT_ENABLED", "section4/src/harness_orchestrator/api.py", 1141, "DICT_LITERAL"),
    ("NO_STAGING", "section4/src/harness_orchestrator/api.py", 1388, "DICT_LITERAL"),
    ("INVALID_CURSOR", "section4/src/harness_orchestrator/runs_index.py", 399, "DICT_LITERAL"),
    ("SECURITY_POLICY_VIOLATION", "section5/src/harness_sandbox/api.py", 170, "DICT_LITERAL"),
    ("SECURITY_POLICY_VIOLATION", "section5/src/harness_sandbox/api.py", 190, "DICT_LITERAL"),
    ("GUEST_PORTAL_ONLY", "contracts/src/harness_contracts/fastapi_auth.py", 84, "DICT_LITERAL"),
    ("TIER_CAP_REACHED", "contracts/src/harness_contracts/tiers.py", 217, "DICT_LITERAL"),
    ("RUN_EXECUTING", "section4/src/harness_orchestrator/execution.py", 1364, "DICT_LITERAL_BARE"),
    ("SUBTASKS_INCOMPLETE", "section4/src/harness_orchestrator/execution.py", 1369, "DICT_LITERAL_BARE"),
    (None, "section4/src/harness_orchestrator/execution.py", 161, "DICT_Name"),
    (None, "section4/src/harness_orchestrator/execution.py", 408, "DICT_Subscript"),
    (None, "section4/src/harness_orchestrator/control.py", 1013, "DICT_Attribute"),
    ("FORBIDDEN", "section1/src/harness_identity/invites.py", 154, "CALL_ARG0:error_body"),
    ("PRESENCE_DISABLED", "section4/src/harness_orchestrator/presence.py", 322, "CALL_ARG1:err"),
    ("BAD_BRIEF", "section4/src/harness_orchestrator/assignment_plan.py", 106, "CALL_ARG1:_err"),
    ("NOT_LEADER", "section4/src/harness_orchestrator/collab.py", 472, "CALL_ARG1:CollabError"),
    ("INVALID_SIEM_URL", "section1/src/harness_identity/siem_sink.py", 178, "CALL_KW:validate_public_https"),
    ("DIGEST_MISMATCH", "section4/src/harness_orchestrator/collab.py", 1135, "TUPLE_ASSIGN"),
    ("LEADER_MUST_HAND_OFF", "section4/src/harness_orchestrator/participation.py", 37, "CONST_ASSIGN"),
    ("BAD_SEARCH", "section5/src/harness_sandbox/ast_search.py", 193, "DICT_LITERAL"),
    ("CHECKPOINT_UNAVAILABLE", "section4/src/harness_orchestrator/execution.py", 2377, "DICT_LITERAL"),
    ("COLLAB_UNAVAILABLE", "section4/src/harness_orchestrator/api.py", 1151, "DICT_LITERAL"),
    ("CONTROL_UNAVAILABLE", "section4/src/harness_orchestrator/control.py", 1005, "DICT_LITERAL"),
    ("DIFF_APPLY_ERROR", "section5/src/harness_sandbox/api.py", 195, "DICT_LITERAL"),
    ("INVALID_TASK_ID", "section5/src/harness_sandbox/api.py", 148, "DICT_LITERAL"),
    ("NO_REPORT", "section4/src/harness_orchestrator/execution.py", 1389, "DICT_LITERAL_BARE"),
    ("ORGANIZATION_CONTROL_UNAVAILABLE", "section4/src/harness_orchestrator/org_execution_gate.py", 73, "DICT_LITERAL"),
    ("PATH_NOT_FOUND", "section5/src/harness_sandbox/tree_api.py", 75, "DICT_LITERAL"),
    ("PLAN_NOT_FOUND", "section4/src/harness_orchestrator/api.py", 1019, "DICT_LITERAL"),
    ("PROBE_TOO_SOON", "section4/src/harness_orchestrator/api.py", 1115, "DICT_LITERAL"),
    ("PROJECT_LOOKUP_NOT_CONFIGURED", "section5/src/harness_sandbox/api.py", 73, "DICT_LITERAL"),
    ("PROJECT_NOT_FOUND", "section5/src/harness_sandbox/api.py", 89, "DICT_LITERAL"),
    ("RETENTION_HOLD_EXISTS", "section4/src/harness_orchestrator/retention_holds.py", 103, "DICT_LITERAL"),
    ("RETENTION_HOLD_NOT_FOUND", "section4/src/harness_orchestrator/retention_holds.py", 124, "DICT_LITERAL"),
    ("RETENTION_UNAVAILABLE", "section4/src/harness_orchestrator/retention_holds.py", 37, "DICT_LITERAL"),
    ("RUN_NOT_PERSISTED", "section4/src/harness_orchestrator/api.py", 1191, "DICT_LITERAL"),
    ("RUN_TERMINAL", "section4/src/harness_orchestrator/api.py", 831, "DICT_LITERAL"),
    ("SANDBOX_NOT_READY", "section5/src/harness_sandbox/tree_api.py", 154, "DICT_LITERAL"),
    ("SKILL_ERROR", "section4/src/harness_orchestrator/skills.py", 371, "DICT_LITERAL"),
    ("TASK_ID_IN_USE", "section5/src/harness_sandbox/api.py", 154, "DICT_LITERAL"),
    ("TASK_NOT_FOUND", "section5/src/harness_sandbox/api.py", 175, "DICT_LITERAL"),
    ("ALREADY_DECIDED", "section4/src/harness_orchestrator/execution.py", 1393, "DICT_LITERAL_BARE"),
    ("ATTEMPT_IN_PROGRESS", "section4/src/harness_orchestrator/execution.py", 2166, "DICT_LITERAL_BARE"),
]

REVIEWER_32 = [
    "BAD_SEARCH", "CHECKPOINT_UNAVAILABLE", "COLLAB_UNAVAILABLE", "CONTROL_UNAVAILABLE",
    "DIFF_APPLY_ERROR", "GUEST_PORTAL_ONLY", "INVALID_CURSOR", "INVALID_TASK_ID", "LOCKED",
    "NO_STAGING", "ORGANIZATION_CONTROL_UNAVAILABLE", "OWNERSHIP_REQUIRED", "PATH_NOT_FOUND",
    "PILOT_NOT_ENABLED", "PLAN_MISMATCH", "PLAN_NOT_FOUND", "PROBE_TOO_SOON",
    "PROJECT_LOOKUP_NOT_CONFIGURED", "PROJECT_NOT_FOUND", "RETENTION_HOLD_EXISTS",
    "RETENTION_HOLD_NOT_FOUND", "RETENTION_UNAVAILABLE", "RUN_EXECUTING", "RUN_NOT_PERSISTED",
    "RUN_TERMINAL", "SANDBOX_NOT_READY", "SECURITY_POLICY_VIOLATION", "SKILL_ERROR",
    "SUBTASKS_INCOMPLETE", "TASK_ID_IN_USE", "TASK_NOT_FOUND", "TIER_CAP_REACHED",
]


def has(rows, code, file, line, shape):
    hay = rows.get(code, []) if code else [r for v in rows.values() for r in v]
    return any(r[0] == file and r[1] == line and r[3] == shape for r in hay)


def main():
    sites, v3sites, v3known = extract_v4()
    allrows = [r for rows in sites.values() for r in rows]
    print("SNAPSHOT", S)
    print("V3_DIRS", [str(d.relative_to(S)) for d in V3_DIRS])
    print("V4_DIRS", [str(d.relative_to(S)) for d in DIRS])
    print("CALLEES_V3", len(v3known), sorted(v3known))
    print("V3 TOTALS SITES", sum(len(v) for v in v3sites.values()), "CODES", len(v3sites))
    print("V4 TOTALS SITES", len(allrows), "CODES", len(sites))
    shapes = Counter(r[3] if r[3].startswith("DICT") or r[3] in ("CONST_ASSIGN", "TUPLE_ASSIGN")
                     else r[3].split(":")[0] + ":" + r[3].split(":")[1] if ":" in r[3] else r[3]
                     for r in allrows)
    print("SHAPES", len(shapes), shapes.most_common())
    failures = 0
    for code, file, line, shape in KNOWN:
        ok = has(sites, code, file, line, shape)
        if not ok:
            failures += 1
        print("KNOWN", code or "<no-code>", shape, file + ":" + str(line), "PASS" if ok else "FAIL")
    print("KNOWN_TOTAL", len(KNOWN), "PASS", len(KNOWN) - failures, "FAIL", failures)
    missing32 = [c for c in REVIEWER_32 if c not in sites]
    print("REVIEWER_32 present", len(REVIEWER_32) - len(missing32), "of", len(REVIEWER_32), "MISSING", missing32)
    added = sorted(set(sites) - set(v3sites))
    removed = sorted(set(v3sites) - set(sites))
    print("DIFF codes added", len(added), added)
    print("DIFF codes removed", len(removed), removed)
    args = sys.argv[1:]
    if "--json" in args:
        out = Path(args[args.index("--json") + 1])
        out.write_text(json.dumps({
            "snapshot": str(S),
            "v3_codes": sorted(v3sites),
            "v3_sites": {c: [list(r) for r in v] for c, v in v3sites.items()},
            "v4_sites": {c: [list(r) for r in v] for c, v in sites.items()},
            "added": added, "removed": removed, "known_failures": failures,
            "reviewer32_missing": missing32,
        }, indent=1))
        print("JSON", out)
    return 1 if failures or removed or missing32 else 0


if __name__ == "__main__":
    sys.exit(main())
