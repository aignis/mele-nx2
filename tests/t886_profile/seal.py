#!/usr/bin/env python3
from pathlib import Path
import json,hashlib,subprocess,struct
r=Path(__file__).resolve().parents[2];o=r/'out/t886_profile'
def sha(p):
 h=hashlib.sha256()
 with p.open('rb') as f:
  for b in iter(lambda:f.read(1024*1024),b''):h.update(b)
 return h.hexdigest()
tests=[]
for cmd in [['python3','tests/t886_profile/test_collector.py'],['python3','-m','unittest','discover','-s','tests/host_sample','-v']]:
 q=subprocess.run(cmd,cwd=r,capture_output=True,text=True);tests.append(dict(command=cmd,rc=q.returncode,stdout=q.stdout,stderr=q.stderr));assert q.returncode==0
(o/'tests.json').write_text(json.dumps(tests,indent=2))
runs=[]
for w in [1,2]:
 c=o/str(w);d=json.loads((c/'result.json').read_text());a=json.loads((c/'analysis.json').read_text());s=json.loads((c/'supplement.json').read_text());g=(c/'gdb.log').read_text();raw=(c/'rawsamples.bin').read_bytes();first=struct.unpack_from('<QQqQQQQQ',raw)
 assert d['reason']=='FLIP330' and d['accepted']>=1000 and not d['errors'] and not d['conflicts'] and d['gdb_rc']==0
 assert '$2 = '+hex(first[3]) in g and str(d['main_tid']) in g
 assert len(raw)//64==d['records']==d['accepted']==a['accepted']
 flips=json.loads((c/'flips.json').read_text());assert [x['id'] for x in flips]==list(range(1,331))
 sent=json.loads((c/'sent.json').read_text());assert all(30<=x['flip']<330 for x in sent)
 runs.append(dict(**d,primary_coverage=a['coverage'],supplemental_coverage=s['coverage'],unresolved=s['still_unknown'],gdb_first_interrupted_pc_matches_raw=True,guest_functions=[x for x in a['functions'] if x['category']=='guest'][:10],separation=a['separation']))
files={str(p.relative_to(o)):dict(bytes=p.stat().st_size,sha256=sha(p)) for p in o.rglob('*') if p.is_file() and p.name!='delivery.json'}
receipt=dict(status='DIAGNOSTIC_PROFILE_COMPLETE',base72='885e92889c517e24e5069126df3cbdaa8ea9ae30',reference='/home/icasula/e2-t886-pc72/out/t886/final-delivery.json',identity=json.loads((o/'identity.json').read_text()),load_bias=0,load_bias_evidence='Static ET_EXEC; HOST_SAMPLING anchor == GDB &host_sample; info files, maps retained per window',runs=runs,files=files,interpretation=['Wall samples only, never CPU time or performance gain.','Timed T886 runs preserved separately and unmodified.','Known instruction calculation sites include context helper, indirect lookup and bridges; guest function counts mix calculation with unverified polling.','HLE exact symbol list retained; synchronization and yield/pacing site counts separate.','Polling not independently established; no inferred waiting duration from symbols.','T886 work equivalence remains unaccredited; no Switch performance claim.','Only main.o replaced for async-signal-safe directed sampling; 515 other objects unchanged.','No optimization, NRO, FTP or DeviceLost changes.'])
(o/'delivery.json').write_text(json.dumps(receipt,indent=2));print('SEALED',[(x['accepted'],x['supplemental_coverage']) for x in runs])
