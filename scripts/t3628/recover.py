"""Complete exact auxiliary inventory; never substitute a missing selected source."""
from pathlib import Path
import subprocess,json,hashlib
R=Path('V:/masseffect/me1-sw2');M=Path('metadata/tasks/T3624');F=Path('runtime/switch/frozen_aux'); sha=lambda b:hashlib.sha256(b).hexdigest()
j=json.loads(subprocess.check_output(['git','show','24d2105c:out/t1958-rebuild/final-inputs.json']));r=json.loads((M/'recovery.json').read_text());pins=[];missing=[]
for x in j['inputs']:
 p=x.get('git_path') or ''
 if not(p.startswith('out/pd3-gen/') or p.endswith('/dispatch_gen_patched.c')):continue
 pins.append(x);src=R/p
 if not src.is_file() and p.endswith('/dispatch_gen_patched.c'):
  src=F/'selected/dispatch_gen_patched.c'
 if not src.is_file():missing.append(dict(original_path=p,expected_sha256=x['sha256_after'],reason='Exact pinned source absent at original path; no substitution'));continue
 b=src.read_bytes();assert sha(b)==x['sha256_after'],p
 dst=F/(Path(p).relative_to('out') if p.startswith('out/') else Path('selected/dispatch_gen_patched.c'));dst.parent.mkdir(parents=True,exist_ok=True);dst.write_bytes(b)
 if not any(z['original_path']==p for z in r['generated']):r['generated'].append(dict(path=dst.as_posix(),original_path=p,sha256=sha(b),pin='24d2105c:out/t1958-rebuild/final-inputs.json',bytes=len(b)))
r['selected_dispatch']=dict(original_path='runtime/switch/build-133-savedata-names-ME1/dispatch_gen_patched.c',expected_sha256='5bc51de691368406243d3541627469e19cd7a5e1473c3826ddf9dbbec669ea59',status='MISSING' if missing else 'RECOVERED',alternatives_usable=False)
r['retained_unselected_dispatch']=[z['path'] for z in r['generated'] if z['original_path'].endswith('/dispatch_gen.c')]
r['missing_exact_inputs']=missing;r['correction_task']='T3628';r['limits'].append('Retained unpatched dispatch variants are NOT the selected dispatch_gen.o source; selected patched bytes must be recovered before compiling that unit')
(M/'recovery.json').write_text(json.dumps(r,indent=2)+'\n');Path('metadata/tasks/T3628/exact-pins.json').write_text(json.dumps(dict(task='T3628',origin='24d2105c:out/t1958-rebuild/final-inputs.json',inputs=pins,missing=missing),indent=2)+'\n');print('exact pins',len(pins),'missing',missing)
