"""Native negative gates; never starts the game or changes the guest protocol."""
from pathlib import Path
import importlib.util,json,hashlib,datetime
W=Path(__file__).resolve().parents[2];R=Path('V:/masseffect/me1-sw2');O=R/'out/t2417/negative';O.mkdir(exist_ok=True)
spec=importlib.util.spec_from_file_location('transport',W/'scripts/t2378/run.py');t=importlib.util.module_from_spec(spec);spec.loader.exec_module(t);t.O=O
remote=json.loads((R/'out/t2417/bank/launched.json').read_text())['remote'];rows=[]
for mode in ['F3_AF','relaxed','T2390']:
 for cause in ['reentry','overlap','publish','return']:
  args=[mode,'negative',cause];out=t.shell('timeout -s KILL 20 '+remote+'/'+mode+' negative '+cause+' 2>&1; echo RETURN=$?')
  assert 'RETURN=80' in out and 'INVARIANT_FAIL' in out,(args,out)
  rows.append(dict(binary=mode,args=args,output=out))
p=R/'out/t2406/witness-bank';h=hashlib.sha256(p.read_bytes()).hexdigest();t.call(['push',str(p),remote+'/witness-bank']);assert t.shell('sha256sum '+remote+'/witness-bank').split()[0]==h;t.shell('chmod 755 '+remote+'/witness-bank')
for active in ['absent','0','1']:
 for case in ['valid','range','reentry','overlap','W','R','reset','live','unowned','release','past_W','early_reset']:
  env='env -i PATH=/system/bin:/system/xbin '+('' if active=='absent' else 'ME1_RING_WITNESS='+active+' ')
  out=t.shell(env+'timeout -s KILL 20 '+remote+'/witness-bank '+case+' 2>&1; echo RETURN=$?')
  negative=active=='1' and case!='valid'
  assert ('RING_INVARIANT_FAIL' in out)==negative and ('RETURN=0' in out)==(not negative),(active,case,out)
  if negative:assert 'RETURN=134' in out,(active,case,out)
  rows.append(dict(binary='T2406 same witness.o',active=active,case=case,output=out))
(O/'results.json').write_text(json.dumps(dict(status='PASS_NATIVE_NEGATIVE_GATES',utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),witness_bank_sha256=h,rows=rows),indent=2));print('PASS_NATIVE_NEGATIVE_GATES',len(rows))
