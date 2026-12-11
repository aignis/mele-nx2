from pathlib import Path
import subprocess,json,time,hashlib
r=Path(__file__).resolve().parents[2];root=Path('/mnt/v/masseffect/me1-sw2');o=root/'out/t3178'/str(time.time_ns());o.mkdir(parents=True)
p=subprocess.run(['python3',str(r/'tests/t3173/run.py')],capture_output=True,text=True);(o/'writers.log').write_text(p.stdout+p.stderr);assert p.returncode==0,p.stderr
receipt=Path(json.loads((root/'out/t3173/latest.json').read_text())['receipt']);src=r/'runtime/switch/source';text=(src/'runtime_lift.c').read_text();start=text.index('void lift_capture_exit_finalize(');end=text.index('\n}\n',start)+3;(o/'finalize.inc').write_text(text[start:end]);cases=[]
for fixture in ['late_sync','pre_exit']:
 cmd=['cc','-std=c11','-D_POSIX_C_SOURCE=200809L','-I'+str(src),'-I'+str(receipt.parent),'-I'+str(o),str(r/'scripts/t3178'/(fixture+'.c')),str(receipt.parent/'exit.o'),'-Wl,--wrap=fsync','-o',str(o/fixture)];p=subprocess.run(cmd,capture_output=True,text=True);assert p.returncode==0,p.stderr
 for earlier in ['0','1']:
  p=subprocess.run([str(o/fixture),earlier],capture_output=True,text=True);(o/(fixture+'-'+earlier+'.log')).write_text(p.stdout+p.stderr);assert p.returncode==0,p.stderr;cases.append({'fixture':fixture,'earlier_ENOSPC':earlier=='1','stdout':p.stdout})
result={'status':'PASS','cases':cases,'real_writers_receipt':str(receipt),'runtime_finalizer_sha256':hashlib.sha256((o/'finalize.inc').read_bytes()).hexdigest(),'limits':['Real production finalizer and shutdown functions; sampler/profile/session-end side effects stubbed in finalizer bank','HUD ack simulated with matching/stale revision; E3 must carry revision from status text to actual final draw','No NRO or physical launcher-return validation']};(o/'receipt.json').write_text(json.dumps(result,indent=2));(o.parent/'latest.json').write_text(json.dumps({'receipt':str(o/'receipt.json')}));print(json.dumps(result))
