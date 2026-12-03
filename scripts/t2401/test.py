"""Local functional gate; never accesses Thor."""
import json,subprocess,re,hashlib
from pathlib import Path
O=Path('/mnt/v/masseffect/me1-sw2/out/t2401');rows=[]
for mode in ['F3_AF','relaxed','T2390']:
 for args in [['1000','0'],['1000','1'],* [['negative',s] for s in ['reentry','overlap','publish','return']]]:
  p=subprocess.run(['qemu-aarch64-static','-cpu','max',str(O/'arm-package'/mode),*args],capture_output=True,text=True,timeout=30)
  expected=80 if args[0]=='negative' else 0
  assert p.returncode==expected,(mode,args,p.returncode,p.stdout,p.stderr)
  if expected==0:assert len(set(re.findall(r'tid=(\d+)',p.stdout)))==3
  else:assert 'INVARIANT_FAIL' in p.stderr
  log=O/(mode+'-'+'-'.join(args)+'.log');log.write_text(p.stdout+p.stderr)
  rows.append(dict(mode=mode,args=args,rc=p.returncode,sha256=hashlib.sha256(log.read_bytes()).hexdigest(),output=p.stdout+p.stderr))
(O/'qemu.json').write_text(json.dumps(dict(status='PASS_FUNCTIONAL_ONLY',runs=rows),indent=2)+'\n')
print('PASS',len(rows),'runs; two producer TIDs; wrap/reuse; four explicit negative witnesses per variant')
