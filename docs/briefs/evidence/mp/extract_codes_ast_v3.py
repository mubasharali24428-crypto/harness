import ast, re, sys
from pathlib import Path
S=Path('/private/tmp/hy4-b19/snap')
DIRS=[S/'section4/src/harness_orchestrator',S/'section1/src/harness_identity']
FILES=sorted(p for d in DIRS for p in d.glob('*.py'))
CODE=re.compile(r'^[A-Z][A-Z0-9_]{3,}$')
def name(n):
  f=n.func
  return f.id if isinstance(f,ast.Name) else f.attr if isinstance(f,ast.Attribute) else None
def sl(v): return v.value if isinstance(v,ast.Constant) and isinstance(v.value,str) and CODE.match(v.value) else None
# find callee names from printout classes/helpers that are CALLED with an uppercase literal in arg 0-2
known=set()
for p in FILES:
  for n in ast.walk(ast.parse(p.read_text())):
    if isinstance(n,ast.Call):
      nm=name(n)
      if nm and any(sl(a) for a in n.args[:3]):
        known.add(nm)
      for kw in n.keywords:
        if kw.arg=='code' and sl(kw.value): known.add(nm)
print('CALLEES',len(known),sorted(known))
sites={}; callees_used=set()
for p in FILES:
  tree=ast.parse(p.read_text())
  parents={c:n for n in ast.walk(tree) for c in ast.iter_child_nodes(n)}
  for n in ast.walk(tree):
    if isinstance(n,ast.Call):
      nm=name(n)
      if nm not in known: continue
      c=None; st=None
      for i,a in enumerate(n.args[:3]):
        if sl(a): c=sl(a); st=str(i)
      for kw in n.keywords:
        if kw.arg=='code' and sl(kw.value): c=sl(kw.value); st='code='
      if c:
        sites.setdefault(c,[]).append((p.name,n.lineno,nm,st)); callees_used.add(nm)
    if isinstance(n,ast.Dict):
      for k,v in zip(n.keys,n.values):
        if sl(k)=='ERROR' and isinstance(v,ast.Dict):
          for k2,v2 in zip(v.keys,v.values):
            if sl(k2)=='code' and sl(v2): sites.setdefault(sl(v2),[]).append((p.name,n.lineno,'error.code-literal','dict'))
    if isinstance(n,ast.Assign):
      vals=n.value.elts if isinstance(n.value,ast.Tuple) else [n.value]
      for t in n.targets:
        if isinstance(t,ast.Name) and CODE.match(t.id) and sl(vals[0]):
          sites.setdefault(sl(vals[0]),[]).append((p.name,n.lineno,'const '+t.id,'const'))
      if len(n.targets)==1 and isinstance(n.targets[0],ast.Tuple):
        for i,t in enumerate(n.targets[0].elts):
          if isinstance(t,ast.Name) and t.id=='code' and i<len(vals) and sl(vals[i]):
            sites.setdefault(sl(vals[i]),[]).append((p.name,n.lineno,'tuple assign','tuple'))
print('SITES',sum(len(v) for v in sites.values()),'CODES',len(sites))
for c in ('BAD_BODY','AGENT_BUDGET_EXHAUSTED','PRESENCE_DISABLED','TOO_MANY_DEVICES','DIGEST_MISMATCH','LEADER_MUST_HAND_OFF','LAST_OWNER','BAD_BRIEF'):
  print('KNOWN',c,'PASS' if c in sites else 'FAIL',sites.get(c,[])[:4])