"""Prepare one corrected-control profile, original NZCV bridge; reuse T2544 sampling."""
from pathlib import Path
import subprocess,sys,json,shutil,hashlib
W=Path(__file__).resolve().parents[2];R=Path('V:/masseffect/me1-sw2/out');O=R/'t2814/profile';O.mkdir(exist_ok=True,parents=True);src=R/'t2737/pair-run-0-off';control=R/'t2814/control'
assert json.loads((R/'t2806/evaluation.json').read_text())['status']=='COMPLETE_8_PAIRS';assert json.loads((R/'t2814/elf-gates.json').read_text())['original_bridge']
for n in ['save-inventory.json','heap-test.json','task-test.json','analyze.py']:shutil.copyfile(src/n,O/n)
for n in ['thor-manifest.json','symbols.json']:shutil.copyfile(control/n,O/n)
old=json.loads((src/'thor-manifest.json').read_text())['binary']['sha256'];m=json.loads((O/'thor-manifest.json').read_text());h=m['binary']['sha256']
for n in ['launch.py','run.py','collect.py','measure.py']:
 t=(src/n).read_text().replace('t2737/pair-run-0-off','t2814/profile').replace(old,h)
 if n=='run.py':
  a=t.index(" subprocess.run([sys.executable,str(O/'measure.py')");b=t.index('except Exception as error:',a);t=t[:a]+" subprocess.run([sys.executable,str(O/'capture.py')],check=True)\n"+t[b:]
 (O/n).write_text(t)
for n in ['capture.py','reduce.py']:
 t=(W/'scripts/t2544'/n).read_text().replace('out/t2544-thor-selfcpu','out/t2814/profile').replace("'t2544-thor-selfcpu'","'t2814/profile'").replace("M=W/'metadata/tasks/T2544'","M=W/'metadata/tasks/T2814'").replace("task='T2544'","task='T2814'").replace('W=Path(__file__).resolve().parents[2]','W=Path('+repr(str(W))+')');(O/n).write_text(t)
# Existing explicit symbol classifier; keep local label folding in separate top50.
t=(W/'scripts/t2772/categories.py').read_text().replace('out/t2772','out/t2814/profile').replace("W/'metadata/tasks/T2772'","W/'metadata/tasks/T2814'").replace("task='T2772'","task='T2814'").replace('W=Path(__file__).resolve().parents[2]','W=Path('+repr(str(W))+')');(O/'categories.py').write_text(t)
(O/'native-symbols.txt').write_text(subprocess.check_output(['wsl','-d','Ubuntu','--','aarch64-linux-gnu-nm','-n',m['binary']['path']],text=True))
M=W/'metadata/tasks/T2814';M.mkdir(parents=True,exist_ok=True);identity=dict(task='T2814',base='T2592 corrected Thor control',candidate_NZCV=False,candidate_parity=False,candidate_semaphore=False,binary=m['binary'],map_sha256=hashlib.sha256((control/'thor.map').read_bytes()).hexdigest(),native_symbols_sha256=hashlib.sha256((O/'native-symbols.txt').read_bytes()).hexdigest(),scope='Main TID self CPU-clock:u 99Hz 185s; same typed Normandy stationary; no physical GPU/CP',limits=['Thor corrected mathematical opcode route; correction is not a Switch gain.','Thor-only sceSaveData strncmp not common cost.','Native TLS differs from Switch TLS; compare complete HLE wrapper, no isolated-label gain attribution.'])
(M/'identity.json').write_text(json.dumps(identity,indent=2));(O/'identity.json').write_text(json.dumps(identity,indent=2));print('PREPARED_CORRECTED_PROFILE_ORIGINAL_BRIDGE')
