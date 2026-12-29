"""Compare the historical GS-DSL dataset to a separately downloaded upstream file."""
import argparse,hashlib,json,re
from pathlib import Path
p=argparse.ArgumentParser()
p.add_argument('local',type=Path)
p.add_argument('upstream',type=Path)
a=p.parse_args()
b=a.local.read_bytes()
c=a.upstream.read_bytes()
expected='77b1a4d202e1e3bd489fbc2b860be4b9b1c1d438e83094ebe1137d153fc0f98e'
assert b==c
assert hashlib.sha256(b).hexdigest()==expected
rows={}
for l in b.decode('utf-8-sig').splitlines():
    if not l.strip(): continue
    i,s=l.split(None,1)
    assert re.fullmatch(r'A\d{6}',i) and i not in rows
    rows[i]=tuple(map(int,s.strip(', ').split(',')))
assert len(rows)==10000
assert all(len(v)>=35 for v in rows.values())
assert list(rows)==sorted(rows)
print(json.dumps(dict(sha256=expected,byte_identical=True,byte_count=len(b),ids=len(rows),
  first_id=min(rows),last_id=max(rows),min_terms=min(map(len,rows.values())),
  max_terms=max(map(len,rows.values())),max_digits_first35=max(len(str(abs(x))) for r in rows.values() for x in r[:35]),
  queries=2*len(rows),zero_next1={n:sum(v[n]==0 for v in rows.values()) for n in (15,25)},
  zero_in_next10={n:sum(0 in v[n:n+10] for v in rows.values()) for n in (15,25)}),indent=2))
