"""Recover pinned auxiliary source inputs only; no build, generator or corpus mutation."""
from pathlib import Path
import subprocess,json,hashlib
R=Path('V:/masseffect/me1-sw2'); M=Path('metadata/tasks/T3624'); F=Path('runtime/switch/frozen_aux'); sha=lambda b:hashlib.sha256(b).hexdigest()
j=json.loads(subprocess.check_output(['git','show','24d2105c:out/t1958-rebuild/final-inputs.json']))
report=json.loads((M/'recovery.json').read_text());report['generated']=[];report['historical_receipts']=[]
for x in j['inputs']:
 p=x.get('git_path') or ''
 if p not in ['out/lift-gen/shims_gen.c','out/lift-gen/dispatch_gen.c','out/lift-gen/dispatch_gen.h','out/codex-imports/final/import_map.c','out/codex-imports/final/import_map.h','out/pd3-gen/dispatch_gen.c','out/pd3-gen/dispatch_gen.h']:continue
 b=(R/p).read_bytes();assert sha(b)==x['sha256_after'],p
 dst=F/Path(p).relative_to('out');dst.parent.mkdir(parents=True,exist_ok=True);dst.write_bytes(b)
 report['generated'].append(dict(path=dst.as_posix(),original_path=p,sha256=sha(b),pin='24d2105c:out/t1958-rebuild/final-inputs.json',bytes=len(b)))
for d,n in [('t2309-f3','lift_trace_capture'),('t2309-f3','lift_trace_capture_switch'),('t3179','lift_scene_switch')]:
 src=R/'out'/d/(n+'.o.receipt.json');b=src.read_bytes();rec=json.loads(b);runtime=next(x for x in report['runtime'] if x['path'].endswith('/'+n+'.c'))
 assert any(x['sha256_after']==runtime['sha256'] for x in rec['sources']),n
 dst=M/'receipts'/(n+'.o.receipt.json');dst.parent.mkdir(parents=True,exist_ok=True);dst.write_bytes(b)
 report['historical_receipts'].append(dict(path=dst.as_posix(),original_path=src.as_posix(),sha256=sha(b),source_matches=True))
b=(R/'out/pd3-gen/filelist.txt').read_bytes();assert sha(b).startswith('c15afad4'),sha(b)
dst=F/'filelist.txt';dst.write_bytes(b);report['filelist']=dict(path=dst.as_posix(),original_path='out/pd3-gen/filelist.txt',sha256=sha(b),use='Frozen input to separate gen_filelist assembly; do not regenerate or embed guest payloads')
report['limits']=['Recovered inputs only, no compilation/link validation','Historical receipts do not certify new objects','Generated inputs retain separate lift-gen/pd3-gen identities; no T72/T2048 substitutions','Build configuration, backend and shared current headers untouched'];report['missing']=[]
(M/'recovery.json').write_text(json.dumps(report,indent=2)+'\n');print('RECOVERED',len(report['generated']),'generated inputs,',len(report['historical_receipts']),'runtime receipts; filelist',sha(b),flush=True)
