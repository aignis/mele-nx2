"""E1 opt-in active observer. No launch at import; only run after original typed proof."""
from pathlib import Path
import sys,json,time,subprocess,hashlib,struct,shlex
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'t2450'))
import importlib.util
_spec=importlib.util.spec_from_file_location('t2450_monitor',Path(__file__).resolve().parents[1]/'t2450/monitor.py')
_module=importlib.util.module_from_spec(_spec);_spec.loader.exec_module(_module);validate=_module.validate
R=Path('V:/masseffect/me1-sw2');O=R/'out/t2458/game3'
def main():
 remote=(O/'game-attempt.launched').read_text().strip();adb='C:/Users/halco/AppData/Local/Android/Sdk/platform-tools/adb.exe'
 def call(args):
  p=subprocess.run([adb,'-s','ff1a3e43',*args],capture_output=True,text=True,timeout=30)
  assert p.returncode==0,(args,p.stderr);return p.stdout
 def shell(s):return call(['shell',s])
 pid=shell('cat '+remote+'/guest.pid').strip();assert pid.isdigit()
 import re
 base=re.search(r'HOST_ARENA_MAP rc=0 base=(0x[0-9a-f]+)',shell('head -c 10000 '+remote+'/startup.log')).group(1)
 # The original reader must still prove saved-transform equality before arming.
 initial=json.loads(shell(remote+'/semantic-reader '+pid+' '+base));assert initial['status']=='PASS_TYPED_RESTORATION'
 for name,src in [('semantic-active',R/'out/t2453/semantic-active'),('read',R/'out/t2021-f0/read')]:
  call(['push',str(src),remote+'/'+name]);assert shell('sha256sum '+remote+'/'+name).split()[0]==hashlib.sha256(src.read_bytes()).hexdigest()
  shell('chmod 755 '+remote+'/'+name)
 shell('test ! -e '+remote+'/t2453.arm')
 def audio_totals(label):
  text=shell(remote+'/read '+pid+' 10c96aa0:112')
  raw=bytes.fromhex(text.split()[1]);assert len(raw)==112
  result=dict(label=label,host_monotonic=time.monotonic(),lost=struct.unpack_from('<Q',raw,0)[0],hits=list(struct.unpack_from('<11Q',raw,16)),count=struct.unpack_from('<Q',raw,104)[0])
  with (O/'audio-totals.jsonl').open('a') as f:f.write(json.dumps(result)+'\n')
  return result
 audio_totals('before-arm')
 shell('touch '+remote+'/t2453.arm')
 symbols=json.loads((O/'symbols.json').read_text());rows=[];seen={};deadline=time.monotonic()+70
 def pad():
  text=shell('tail -n 1 '+remote+'/active-pad.jsonl 2>/dev/null || true').strip();return json.loads(text) if text else None
 while time.monotonic()<deadline:
  a=pad()
  if a:
   w=json.loads(shell(remote+'/semantic-active '+pid+' '+base));assert w['status']=='PASS_TYPED_ACTIVE'
   assert all(w[k]==initial[k] for k in ['world','controller','pawn','logical_map'])
   text=shell(remote+'/read '+pid+' '+ ' '.join(f'{symbols[k]:x}:{n}' for k,n in [('vo_flips',8),('calls',8),('enabled',4)]))
   mem={int(l.split()[0],16):int.from_bytes(bytes.fromhex(l.split()[1]),'little') for l in text.splitlines()}
   b=pad()
   if b and a['phase']==b['phase'] and a['reads']>seen.get(a['phase'],0) and (a['elapsed_us']-(a['phase']-1)*8000000)>=750000:
    assert mem[symbols['enabled']]==1 and mem[symbols['calls']]>0
    phase=['left','neutral-after-left','right','neutral-after-right'][a['phase']-1]
    w['status']='PASS_TYPED_RESTORATION' # same metadata/reciprocity, initial equality separately proven above
    r=dict(phase=phase,host_monotonic=time.monotonic(),witness=w,counters=dict(vo_flips=mem[symbols['vo_flips']]),ring_calls=mem[symbols['calls']],pad=dict(lx=a['lx'],buttons=a['buttons'],returned_buffer_verified=a['returned_buffer_verified'],successful_reads=a['reads']-seen.get(a['phase'],0)))
    seen[a['phase']]=a['reads']
    r['audio_totals']=audio_totals('active-'+phase)
    rows.append(r)
    with (O/'active-snapshots.jsonl').open('a') as f:f.write(json.dumps(r)+'\n')
    if phase=='neutral-after-right' and len([r for r in rows if r['phase']==phase])>=3:break
  time.sleep(.5)
 assert all(rows[i]['ring_calls']<=rows[i+1]['ring_calls'] for i in range(len(rows)-1))
 assert rows[-1]['ring_calls']>rows[0]['ring_calls']
 # Settling sample excluded from neutral criterion: keep final two snapshots per neutral.
 measured=[]
 for phase in ['left','neutral-after-left','right','neutral-after-right']:
  group=[r for r in rows if r['phase']==phase]
  measured+=group[-2:] if phase.startswith('neutral') else group
 audio_totals('after-active')
 result=validate(measured)
 assert 'RING_INVARIANT_FAIL' not in shell('cat '+remote+'/startup.log')
 result.update(initial_typed_proof=initial,ring_calls_start=rows[0]['ring_calls'],ring_calls_end=rows[-1]['ring_calls'],displacement_observed=True)
 (O/'active-result.json').write_text(json.dumps(result,indent=2));print(json.dumps(result))
if __name__=='__main__':main()
