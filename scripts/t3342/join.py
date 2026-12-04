"""Join NEW original OFF telemetry to same-root native bank; no binary mutation."""
import json,hashlib,importlib.util,copy,subprocess
from pathlib import Path
R=Path('/mnt/v/masseffect/me1-sw2');W=Path(__file__).resolve().parents[2];O=R/'out/t3342'
def load(p):return json.loads(Path(p).read_text())
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
producer=load(O/'producer.json');run=Path(producer['run']);originals={str(p):sha(p)for p in run.iterdir()if p.is_file()};spec=load(R/'out/t3339/joint-spec.json');assert {k:spec[k]for k in ('build','run','marker')}==producer['identity']
spec['image_adapter']=dict(image_run=str(run),image=dict(path=str(run/'scene.ppm'),sha256=sha(run/'scene.ppm')),receipt=dict(path=str(run/'scene.json'),sha256=sha(run/'scene.json')))
sp=importlib.util.spec_from_file_location('joint',W/'scripts/t3299/read.py');m=importlib.util.module_from_spec(sp);sp.loader.exec_module(m);result=m.read(spec);assert result['core_complete'] and result['clock_coverage'] and result['presentation_cut_coverage'] and result['image_interval_complete'],result['issues'];assert result['image_adapter']['accepted'];assert not result['scene_coverage'] and not result['complete']
(O/'joint-spec.json').write_text(json.dumps(spec,indent=2));(O/'joint-result.json').write_text(json.dumps(result,indent=2));(O/'spec-patch.json').write_text(json.dumps(result['image_adapter']['spec_patch'],indent=2))
sp=importlib.util.spec_from_file_location('images',W/'scripts/t3339/images.py');im=importlib.util.module_from_spec(sp);sp.loader.exec_module(im);negatives=[]
for case in ['foreign-build','foreign-run','foreign-mark']:
 q=copy.deepcopy(spec)
 if case=='foreign-build':q['build']='f'*32
 elif case=='foreign-run':q['run']='f'*32
 else:q['marker']['timestamp_ns']+=1
 r=im.read(q);assert not r['accepted'];negatives.append(dict(case=case,issues=r['issues']))
assert all(sha(p)==h for p,h in originals.items())
canonical=R/'out/t3336/T3336-JOINT-ME1.nro';expected='40bf9dc9b0bbe563b872cf86b1dfacefd4a7fa8e7992734bec3e7a972193219b';assert sha(canonical)==expected
receipt=load(R/'out/t3339/delivery.json');receipt.update(task='T3342',repository_commit=subprocess.check_output(['git','--git-dir='+str(R/'.git'),'rev-parse','e2/t3342-off-root'],text=True).strip(),reader_result=str(O/'joint-result.json'),reader_result_sha256=sha(O/'joint-result.json'),image_adapter_result=result['image_adapter'],core_complete=True,clock_coverage=True,presentation_cut_coverage=True,image_interval_complete=True,complete=False,global_pass=False,binary_unchanged=True,nro_sha256=expected)
receipt['pending']=['Physical scene_ready, camera/save identity and effective scene context have not been observed','Horizon thread/CPU/clock semantics, real GPU outcomes and image capture/scanout not physically accredited','End-to-end OFF-to-joint runtime sequence, visible HUD and auto-close still require their device-session observation','Review and ISA for unchanged canonical NRO'];receipt['capture_capability']='Selected session/SAMPLER + selected profile integration + renderer Snapshots + image writer executed under QEMU with common-root config set before startup; same-root adapter accepted. OFF sampler is a separate controlled bank execution; not one physical session or proof of full runtime wiring.'
receipt['bank_scope']='Root build/run/marker derive from unmodified joint spec before OFF startup. New reserve/writer originals were generated, never relabelled; CPU/clocks/GPU presentation inputs controlled as in existing OFF bank. Native joint producer and 13 lifecycle cases were reused without rerun.'
receipt['producer']=str(O/'producer.json');receipt['originals_sha256']=originals;receipt['negative_identity_checks']=negatives;receipt['stale_foreign_image_block']='Resolved by newly executed same-root producer; old out/t3338 originals remain unchanged and foreign to joint.'
(O/'delivery.json').write_text(json.dumps(receipt,indent=2));print('PASS core/clock/presentation/OFF image intervals; same-root originals accepted; foreign build/run/mark rejected; NRO unchanged; physical scene unobserved')
