from pathlib import Path
import subprocess,json,hashlib,shutil
R=Path(__file__).resolve().parents[2];O=R/'out/t1049'
subprocess.run(['python3',str(Path(__file__).with_name('audit.py')),'--committed'],check=True)
head=subprocess.check_output(['git','-C',str(R),'rev-parse','HEAD'],text=True).strip()
W=Path('/mnt/v/masseffect/me1-sw2/out/t1049')/head[:8];W.mkdir(parents=True,exist_ok=True)
files=['libshadps4_videocore_sw2.a','receipt.json','audit.json','source-tree.json','dependencies.json','test-results.json','build.log','before','after','before.cpp','after.cpp','before-compile.log','after-compile.log','before-qemu.log','after-qemu.log','before-thor.log','after-thor.log']
v=json.loads((O/'receipt.json').read_text())
for n in v['rebuilt']:files.extend([n,n+'.d',n+'.json'])
for n in files:shutil.copy2(O/n,W/n)
(W/'source.patch').write_bytes(subprocess.check_output(['git','-C',str(R),'show','--format=fuller',head]))
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
package=dict(task='T1049',commit=head,branch='e1/t1049-expand-image',worktree=str(R),base=v['base_commit'],files={n:sha(W/n) for n in files+['source.patch']},integration_me1_changed=False,nro_generated=False,ftp_used=False,ready_for_e2=True,physical_visual_validation=False,flicker_causality=False)
(W/'package.json').write_text(json.dumps(package,indent=2)+chr(10))
assert all(sha(W/n)==h for n,h in package['files'].items())
print('PASS package',str(W),flush=True)
