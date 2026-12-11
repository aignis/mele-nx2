"""Native activation/negative gates then a single corrected ON load and stationary attempt."""
from pathlib import Path
import importlib.util,json,hashlib,subprocess,sys,datetime
W=Path(__file__).resolve().parents[2];R=Path('V:/masseffect/me1-sw2');O=R/'out/t2434';G=O/'game'
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
def main():
 q=json.loads((O/'bank-results.json').read_text());assert q['status']=='PASS_IDENTICAL_GAME_HOOK_PATH_QEMU'
 assert sha(O/'witness-bank')==q['binary_sha256'];assert not (G/'game-attempt.launched').exists()
 spec=importlib.util.spec_from_file_location('transport',W/'scripts/t2378/run.py');t=importlib.util.module_from_spec(spec);spec.loader.exec_module(t);t.O=O
 processes=t.shell('ps -A -o PID,NAME,ARGS');assert not any(n in processes for n in ['thor-ring-stress.elf','lift-host','semantic-reader','simpleperf record'])
 remote='/data/local/tmp/me1-t2434-bank';t.shell('mkdir -p '+remote);t.call(['push',str(O/'witness-bank'),remote+'/witness-bank']);assert t.shell('sha256sum '+remote+'/witness-bank').split()[0]==sha(O/'witness-bank');t.shell('chmod 755 '+remote+'/witness-bank')
 rows=[]
 for row in q['runs']:
  active=row['active'];case=row['scenario'];env='env -i PATH=/system/bin:/system/xbin '+('' if active is None else 'ME1_RING_WITNESS='+str(int(active))+' ')
  text=t.shell(env+'timeout -s KILL 20 '+remote+'/witness-bank '+case+' 2>&1; echo RETURN=$?')
  negative=bool(active) and case not in ['valid','init_then_publish']
  assert ('RING_INVARIANT_FAIL' in text)==negative,(row,text)
  assert ('RETURN=134' if negative else 'RETURN=0') in text,(row,text)
  rows.append(dict(active=active,case=case,output=text))
 (O/'native-gates.json').write_text(json.dumps(dict(status='PASS_NATIVE_INIT_AND_NEGATIVES',rows=rows,binary_sha256=sha(O/'witness-bank'),utc=datetime.datetime.now(datetime.timezone.utc).isoformat()),indent=2));print('PASS_NATIVE_INIT_AND_NEGATIVES',len(rows),flush=True)
 G.mkdir(exist_ok=True)
 for n in ['thor-manifest.json','symbols.json']:(G/n).write_bytes((O/n).read_bytes())
 for n in ['save-inventory.json','heap-test.json','task-test.json']:(G/n).write_bytes((R/'out/t2417/on'/n).read_bytes())
 for n in ['launch','run','collect']:
  text=(R/f'out/t2417/on/{n}.py').read_text().replace('t2417/on','t2434/game').replace("out/t2406/bank-results.json","out/t2434/bank-results.json")
  if n=='launch':
   old=json.loads((R/'out/t2417/on/thor-manifest.json').read_text())['binary']['sha256'];new=json.loads((O/'thor-manifest.json').read_text())['binary']['sha256'];text=text.replace(old,new)
  if n=='run':text=text.replace('scripts/t2417/measure.py','scripts/t2434/measure.py')
  (G/(n+'.py')).write_text(text)
 subprocess.run([sys.executable,str(G/'run.py')],check=False)
 assert (G/'result.json').exists(),'Collect original attempt; no automatic retry'
if __name__=='__main__':main()
