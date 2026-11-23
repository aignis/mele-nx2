#!/usr/bin/env python3
import json, re, sys
from pathlib import Path
e=Path(sys.argv[1]);d=e/'validated-run/gate/0';r=json.loads((d/'result.json').read_text());s=(d/'qemu.log').read_text(errors='replace')
tokens=['UNMAPPED','BAD_FREE','STACK_CHK','STALL','VC_MOCK_VIOLATION','LIFT_VC_CAPTURE_FAILED','LIFT_VC_PRESENT_FAILED']
bad={x:s.count(x) for x in tokens}
m=re.findall(r'VC_MOCK_SUMMARY submits=(\d+) presents=(\d+) invalidates=(\d+) max_pairs=(\d+) violations=(\d+)',s)
if not r['ime_data'] or r['contaminated_pids'] or any(bad.values()) or len(m)!=1 or int(m[0][4]) or r['returncode']!=124: raise SystemExit(f'gate failed: {bad} summary={m} result={r}')
trace=(e/'dispatch-test/tier0.trace').read_bytes()
if trace!=(e/'dispatch-test/tier1.trace').read_bytes():raise SystemExit('dispatcher mismatch')
entries=[(int(a,16),int(n)) for a,n in re.findall(r'VC_MOCK_INVALIDATE ([0-9a-f]+) (\d+)',trace.decode())]
if len(entries)!=5:raise SystemExit('unexpected invalidation count')
p=entries[0][0];q=entries[2][0]
if q==p or entries!=[(p,45),(p,48),(q,48),(q+16,4080),(p,1)]:raise SystemExit(f'unexpected ranges/order: {entries}')
v=dict(ime_seconds=r['ime_seconds'],flips=r['ime_data']['flips'],submits=int(m[0][0]),presents=int(m[0][1]),invalidates=int(m[0][2]),max_pairs=int(m[0][3]),violations=int(m[0][4]),errors=bad,log_sha256=r['log_sha256'])
(e/'verified.json').write_text(json.dumps(v,indent=2)+'\n');print(json.dumps(v))
