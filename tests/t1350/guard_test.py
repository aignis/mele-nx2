from pathlib import Path
import subprocess,json,tempfile,shutil,sys
R=Path(__file__).resolve().parents[2];P=Path(sys.argv[1]);O=R/'out/t1350';tool=R/'tests/t1350/link_guard.py'
base=['python3',str(tool),'--package',str(P),'--producer',str(R),'--receipt',str(O/'guard-receipt.json')]
results=[]
def run(name,command,success):
 p=subprocess.run(command,capture_output=True,text=True);(O/(name+'.log')).write_text(p.stdout+p.stderr);assert (p.returncode==0)==success,name;results.append(dict(name=name,status='PASS',expected_accept=success))
run('guard-accept',base+['--link-command',str(P/'link-command-prepared.json')],True)
run('guard-reject-old-make',base+['--link-command','/mnt/v/masseffect/me1-sw2/out/t1346-compose116/link-command.json'],False)
with tempfile.TemporaryDirectory() as tmp:
 t=Path(tmp);shutil.copy2(P/'native-receipt.json',t/'native-receipt.json')
 for n in ['libshadps4_videocore_sw2.a','lift_perf.o','lift_overlay.o','backend.cpp.o']: (t/n).symlink_to(P/n)
 # A separate bad object, preserving the sealed package and source trees.
 (t/'lift_perf.o').unlink();(t/'lift_perf.o').write_bytes(b'old object')
 c=base.copy();c[c.index('--package')+1]=str(t)
 run('guard-reject-old-object',c+['--link-command',str(P/'link-command-prepared.json')],False)
(O/'guard-tests.json').write_text(json.dumps(dict(status='PASS',results=results),indent=2)+'\n')
print('PASS provenance guard accepts correct inputs and rejects old make recipe/stale object')
