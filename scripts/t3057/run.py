"""Reuse the accepted T2772 bank; three bounded 60s self-PC windows."""
from pathlib import Path
import subprocess,sys,json,hashlib,shutil,datetime
R=Path('V:/masseffect/me1-sw2');O=R/'out/t3057';S=R/'out/t2772'
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
O.mkdir(exist_ok=True)
assert not (O/'monitor.started').exists(),'Preserve existing attempt; do not repeat'
identity=json.loads((S/'identity.json').read_text());exe=Path(identity['binary']['path'].replace('/mnt/v/','V:/'))
assert sha(exe)==identity['binary']['sha256']
assert sha(R/'out/t2737/off/thor.map')==identity['map_sha256']
assert sha(S/'native-symbols.txt')==identity['native_symbols_sha256']
for n in ['thor-manifest.json','save-inventory.json','heap-test.json','task-test.json','symbols.json']:
 shutil.copyfile(S/n,O/n)
for n in ['launch.py','run.py','collect.py','measure.py']:
 (O/n).write_text((S/n).read_text().replace('t2772','t3057'))
shutil.copyfile(Path(__file__).with_name('capture.py'),O/'capture.py')
identity.update(task='T3057',windows=3,seconds_per_window=60,antecedent='out/t2772',scope='Linux CPU bank; renderer absent; not Switch performance')
(O/'identity.json').write_text(json.dumps(identity,indent=2))
adb='C:/Users/halco/AppData/Local/Android/Sdk/platform-tools/adb.exe'
p=subprocess.run([adb,'-s','ff1a3e43','shell','perf stat -e task-clock -- sleep 1'],capture_output=True,text=True)
(O/'perf-preflight.json').write_text(json.dumps(dict(command=p.args,rc=p.returncode,stdout=p.stdout,stderr=p.stderr),indent=2))
p=subprocess.run([sys.executable,O/'run.py'],stdout=(O/'run.stdout').open('w'),stderr=(O/'run.stderr').open('w'))
assert p.returncode==0,('Bank failed',p.returncode,'see out/t3057/run.stderr')
subprocess.run([sys.executable,Path(__file__).with_name('reduce.py')],check=True)
