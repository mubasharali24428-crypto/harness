"""Batch 18 W3: AST-based extraction of backend error codes (stdlib only).

Walks Call nodes in section4/src/harness_orchestrator/*.py and section1/src/harness_identity/*.py:
callee name in {_err, _fail, CollabError, ControlError, HTTPException, Refusal, _Refused},
reading the second positional / code= keyword as the code and the first positional / status=
keyword as the HTTP status. Also reads detail={"error": {"code": ...}} dict literals.
Prints the script path, per-file counts, totals and the sorted code set. No writes.
"""
import ast
from pathlib import Path

ROOT = Path(__import__("os").environ.get("HY4_SRC", "/private/tmp/hy4-b18/snap"))
DIRS = [ROOT / "section4/src/harness_orchestrator", ROOT / "section1/src/harness_identity"]
CALLEES = {"_err", "_fail", "CollabError", "ControlError", "HTTPException", "Refusal", "_Refused"}


def callee_name(node):
    f = node.func
    if isinstance(f, ast.Name):
        return f.id
    if isinstance(f, ast.Attribute):
        return f.attr
    return None


def const(node):
    if isinstance(node, ast.Constant) and isinstance(node.value, str):
        return node.value
    return None


def extract(path):
    tree = ast.parse(path.read_text(), filename=str(path))
    out = []
    for node in ast.walk(tree):
        if isinstance(node, ast.Call) and callee_name(node) in CALLEES:
            code = None
            if len(node.args) >= 2:
                code = const(node.args[1])
            if code is None:
                for kw in node.keywords:
                    if kw.arg == "code":
                        code = const(kw.value)
            if code:
                status = None
                if node.args:
                    a = node.args[0]
                    if isinstance(a, ast.Constant) and isinstance(a.value, int):
                        status = a.value
                    elif isinstance(a, ast.Attribute) and a.attr.startswith("HTTP_"):
                        status = a.attr
                out.append((code, status, node.lineno, callee_name(node)))
        if isinstance(node, ast.Dict):
            for k, v in zip(node.keys, node.values):
                if const(k) != "error" or not isinstance(v, ast.Dict):
                    continue
                for k2, v2 in zip(v.keys, v.values):
                    if const(k2) == "code" and const(v2):
                        out.append((const(v2), None, node.lineno, "error.code-literal"))
    return out


def main():
    per_file = {}
    all_sites = []
    for d in DIRS:
        for p in sorted(d.glob("*.py")):
            hits = extract(p)
            if hits:
                per_file[p.name] = hits
                all_sites += [(p.name, *h) for h in hits]
    for name in sorted(per_file):
        codes = sorted({h[0] for h in per_file[name]})
        print(f"FILE {name}: sites={len(per_file[name])} codes={len(codes)}")
    codes = sorted({s[1] for s in all_sites})
    print("TOTAL sites", len(all_sites), "distinct codes", len(codes))
    print("CODES", " ".join(codes))
    for s in sorted(codes):
        sites = [x for x in all_sites if x[1] == s]
        print("CODE", s, "sites", len(sites), "first", sites[0][0] + ":" + str(sites[0][3]))


if __name__ == "__main__":
    main()
