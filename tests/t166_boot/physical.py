#!/usr/bin/env python3
"""Verify E4 T165 physical artifacts and extract the first failed BOOT call."""
from pathlib import Path
import json,sys,hashlib,re
root=Path(sys.argv[1]);m=json.loads((root/'manifest.json').read_text())
assert m['build_id']=='169179d1a16e4ef8a3e13311eaf4d972'
rows=[]
for session in m['sessions']:
 run=session['session_id'];f=next(f for f in session['files'] if f['name']=='emergency.log')
 data=(root/run/'emergency.log').read_bytes()
 assert hashlib.sha256(data).hexdigest()==f['sha256']
 ops=[]
 for line in data.decode().splitlines():
  match=re.search(r'operation=(\S+) result=(-?\d+) errno=(\d+)',line)
  assert match,line
  ops.append(dict(operation=match[1],result=int(match[2]),errno=int(match[3])))
 first=next(o for o in ops if o['result']<0)
 assert first==dict(operation='begin.open',result=-1,errno=5)
 assert ops[-1]==dict(operation='reserve.fail',result=0,errno=5)
 assert dict(operation='reserve.partial',result=5,errno=0) in ops
 assert dict(operation='start.atexit',result=0,errno=0) in ops
 assert dict(operation='start.run.format',result=32,errno=0) in ops
 assert 'operation=begin.write' not in data.decode()
 assert (root/run/'session.partial').stat().st_size==0
 rows.append(dict(run=run,first_failed=first,last_recorded=ops[-1],last_success='start.atexit=0',partial_fd=5,bytes=len(data)))
print(json.dumps(dict(build_id=m['build_id'],sessions=rows),indent=2))
