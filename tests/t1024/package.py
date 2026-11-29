from pathlib import Path
import subprocess,json,shutil,hashlib
R=Path(__file__).resolve().parents[2];O=R/'out/t1024';commit=subprocess.check_output(['git','rev-parse','HEAD'],cwd=R,text=True).strip();W=Path('/mnt/v/masseffect/me1-sw2/out/t1030')/commit[:8];W.mkdir(parents=True,exist_ok=True)
def copy(p,rel=None):
 q=W/(rel or p.name);q.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(p,q)
copy(R/'tests/t1024/retained_collection.json')
for name in ['libshadps4_videocore_sw2.a','delivery.json','plan.json','source-tree.json','audit.json','thor.json','overlay-core.log']:copy(O/name)
library=json.loads((O/'delivery.json').read_text())
for obj in library['objects']:copy(O/obj['object'],Path('renderer')/obj['object'])
# Select only current recipes: audio object from superseded partial is excluded.
runtime=json.loads((O/'runtime/objects.json').read_text());copy(O/'runtime/objects.json',Path('runtime/objects.json'))
for obj in runtime:copy(O/'runtime'/obj['object'],Path('runtime')/obj['object'])
for name in ['alternation','queries','waits','queue','capture','statistics','progress','history','logging','memory','allocation']:
 copy(O/('t1024-'+name));copy(O/(name+'-thor.log'))
(W/'source.patch').write_bytes(subprocess.check_output(['git','diff','--binary','f3d2e32a',commit],cwd=R))
files={str(p.relative_to(W)):dict(bytes=p.stat().st_size,sha256=hashlib.sha256(p.read_bytes()).hexdigest()) for p in W.rglob('*') if p.is_file() and p.name!='receipt.json'}
receipt=dict(task='T1030',specification='T1024 + T1037',commit=commit,branch='e1/t1030-instrumentation',base84='f3d2e32a',renderer='4f10f627',worktree=str(R),documented_scope_reconciled=True,ready_for_review=True,ready_to_propagate=False,no_nro=True,no_ftp=True,validation='Eleven native Thor regression fixtures and host overlay core pass; Switch archive and seven runtime objects compile. No full guest, physical GPU, or game performance claim.',audio_memory='Audio and functional memory accounting preserved. Optional T290/T33/T400/T376/T450 and T31 peaks omitted. New T487/T577 captures require full.',pending='Inventory is explicitly not exhaustive; remaining active optional collection listed in retained_collection.json. Full guest/device validation before propagation',composition='Object recipes deliberately validate exact 84 flags/identity. E2 must regenerate its target identity and rebuild identity-dependent objects when composing a newly named target.',supersedes='out/t1030/883009d9 revision and out/t1030/receipt.json partial commit 6cc525d8',files=files)
(W/'receipt.json').write_text(json.dumps(receipt,indent=2));print('PACKAGED',str(W),len(files),'files')
