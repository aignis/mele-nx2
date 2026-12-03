"""Prepare one residual profile on exact T2592 ELF; never overlaps semaphore measurement."""
from pathlib import Path
import subprocess,shutil,json,hashlib
W=Path(__file__).resolve().parents[2];R=Path('V:/masseffect/me1-sw2');O=R/'out/t2772';O.mkdir(exist_ok=True)
assert json.loads((R/'out/t2747/chain-supervisor.json').read_text())['state']=='COMPLETE'
src=R/'out/t2737/pair-run-0-off'
for n in ['thor-manifest.json','save-inventory.json','heap-test.json','task-test.json','symbols.json','analyze.py']:
 shutil.copyfile(src/n,O/n)
for n in ['launch.py','run.py','collect.py','measure.py']:
 text=(src/n).read_text().replace('t2737/pair-run-0-off','t2772')
 if n=='run.py':
  a=text.index(" subprocess.run([sys.executable,str(O/'measure.py')");b=text.index('except Exception as error:',a);text=text[:a]+" subprocess.run([sys.executable,str(O/'capture.py')],check=True)\n"+text[b:]
 (O/n).write_text(text)
# Existing capture and reducer are reused with paths changed, not a new profiler.
for name in ['capture.py','reduce.py']:
 text=(W/'scripts/t2544'/name).read_text().replace('out/t2544-thor-selfcpu','out/t2772').replace("'t2544-thor-selfcpu'","'t2772'").replace("M=W/'metadata/tasks/T2544'","M=W/'metadata/tasks/T2772'").replace("task='T2544'","task='T2772'")
 text=text.replace('W=Path(__file__).resolve().parents[2]', 'W=Path('+repr(str(W))+')')
 (O/name).write_text(text)
m=json.loads((O/'thor-manifest.json').read_text());exe=Path(m['binary']['path'].replace('/mnt/v/','V:/'));assert hashlib.sha256(exe.read_bytes()).hexdigest()==m['binary']['sha256']
cmd=['wsl','-d','Ubuntu','--','aarch64-linux-gnu-nm','-n',m['binary']['path']];(O/'native-symbols.txt').write_text(subprocess.check_output(cmd,text=True))
M=W/'metadata/tasks/T2772';M.mkdir(parents=True,exist_ok=True)
identity=dict(task='T2772',base='F4-V1+T2592',candidate_parity=False,candidate_semaphore=False,binary=m['binary'],map_sha256=hashlib.sha256((R/'out/t2737/off/thor.map').read_bytes()).hexdigest(),native_symbols_sha256=hashlib.sha256((O/'native-symbols.txt').read_bytes()).hexdigest(),scope='Main PID/TID self instruction PC, cpu-clock:u 99Hz 185s; renderer not linked; diagnostics OFF; typed Normandy stationary')
(M/'identity.json').write_text(json.dumps(identity,indent=2));(O/'identity.json').write_text(json.dumps(identity,indent=2));print('PREPARED_EXACT_ACCEPTED_T2592')
