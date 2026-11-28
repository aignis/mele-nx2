"""Replay preserved PM4 fixtures only; never launches the guest to find variants."""
from pathlib import Path
import json,subprocess,shutil,struct,re,sys
r=Path(__file__).resolve().parents[2];o=r/'out/t791-prepare';cases=Path(sys.argv[1]) if len(sys.argv)>1 else o/'cases';cases.mkdir(exist_ok=False)
runner=(r/'tests/t73/replay.py').read_text().replace('r=Path(__file__).resolve().parents[2]',f'r=Path({str(r)!r})').replace("exe=r/'out/t73/pc-current/replay'","exe=r/'out/t791-prepare/replay'").replace("o=r/'out/t73/replays'",f'o=Path({str(cases)!r})')
runner=runner.replace("o/('package-explicit' if 'explicit' in case else 'package-valid')","r/'out/t794-final/package'")
runner=runner.replace("o/('package-explicit-reject' if 'explicit' in case else 'package-reject')","r/'out/t73/replays/package-explicit-reject'")
seed=r"""
if case=='partial':
 shutil.copytree(r/'out/t73/replays/baseline-explicit/cache',d/'cache')
 generation=next((d/'cache').rglob('generation-0'))
 next(generation.glob('*.spv')).unlink()
 keys=sorted(generation.glob('*.key'))
 raw=bytearray(keys[0].read_bytes());raw[88:92]=struct.pack('<I',477);keys[0].write_bytes(raw)
 raw=bytearray(keys[1].read_bytes()[:88]);raw[72:80]=struct.pack('<Q',1);keys[1].write_bytes(raw+b'\0')
"""
runner='import shutil,struct\n'+runner.replace('command=[str(exe)',seed+"\ncommand=[str(exe)")
(cases/'runner.py').write_text(runner)
results=[]
for case in ['hit-complete','absent','reject-profile','partial']:
 with (cases/(case+'.summary.log')).open('w') as log:subprocess.run([sys.executable,str(cases/'runner.py'),case],stdout=log,stderr=log,check=True)
 result=json.loads((cases/case/'result.json').read_text());log=(cases/case/'run.log').read_text(errors='replace')
 lines=[x for x in log.splitlines() if x.startswith('CACHE_PREP')];assert lines,case
 assert log.index(lines[-1]) < log.index('T8B_INIT'),case
 if case=='hit-complete':
  assert 'keys=45/45 prepared=45 rejected=0 failed=0' in lines[-1]
  assert result['translations']==0 and result['reuse']>0
 elif case=='absent':assert any(x in lines[-1] for x in ['uncovered_no_profile','uncovered_no_keys']) and result['translations']>0
 elif case=='partial':
  assert 'keys=45/45' in lines[-1]
  values=re.search(r'prepared=(\d+) rejected=(\d+) failed=(\d+)',lines[-1]);a,b,c=map(int,values.groups());assert a+b+c==45 and a>0 and b>0 and c>0
  assert result['translations']>0
 baseline=json.loads((r/'out/t73/replays/baseline-explicit/result.json').read_text())
 assert result['images']==baseline['images'],case
 results.append(dict(case=case,final=lines[-1],translations=result['translations'],RGBA='equal'))
s=(r/'runtime/switch/source/runtime_lift.c').read_text();assert s.index('lift_gfx_install(guest,')<s.index('CACHE_PREP phase=guest_start')<s.index('threadCreate(&t, runtime_thread')
(cases/'result.json').write_text(json.dumps(results,indent=2));print(json.dumps(results,indent=2))
