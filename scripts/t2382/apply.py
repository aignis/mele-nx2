"""Future isolated source application. Default is validation only; never links or uploads.
--execute is reserved for a later authorized regeneration. Produces 465 replay
units plus one byte-identical synthetic source; object compilation remains a
separate provenance/ISA gate, not certified by this recipe.
"""
from pathlib import Path
import argparse,json,hashlib,subprocess,shutil
P=argparse.ArgumentParser();P.add_argument('--plan',type=Path,required=True);P.add_argument('--project-root',type=Path,required=True);P.add_argument('--out',type=Path,required=True);P.add_argument('--execute',action='store_true');P.add_argument('--generator-source',type=Path);P.add_argument('--snapshot',type=Path);a=P.parse_args()
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest();d=json.loads(a.plan.read_text())
for rel,h in d['references_sha256'].items():assert sha(a.project_root/rel)==h,rel
inputs=a.project_root/'out/t2213-f3-corpus/inputs'
assert set(d['replay_inputs_sha256'])=={p.name for p in inputs.glob('code_*.s')}
for name,h in d['replay_inputs_sha256'].items():assert sha(inputs/name)==h,name
assert len(d['objects'])==466 and len({r['member'] for r in d['objects']})==466
assert a.out.resolve().parent==(a.project_root/'out').resolve() and a.out.name.startswith('t2382-'), 'Use an isolated out/t2382-* directory'
assert not a.out.exists(),'Require a new output directory; never overwrite another phase'
if not a.execute:print('PASS preflight: 466 objects planned; no generation performed');raise SystemExit
assert a.generator_source and a.snapshot
assert shutil.disk_usage(a.out.parent).free>40*1024**3
C=d['generator_commit'];assert subprocess.check_output(['git','-C',str(a.generator_source),'rev-parse',C],text=True).strip()==C
a.out.mkdir();frozen=a.out/'generator-blobs';frozen.mkdir();rep={};identity={}
paths=subprocess.check_output(['git','-C',str(a.generator_source),'ls-tree','-r','--name-only',C,'pkg','cmd/t2213','go.mod','go.sum'],text=True).splitlines()
for p in paths:
 if not(p.endswith('.go') or p in ['go.mod','go.sum']):continue
 b=subprocess.check_output(['git','-C',str(a.generator_source),'show',C+':'+p]);q=frozen/p.replace('/','_');q.write_bytes(b);rep[str((a.snapshot/p).resolve())]=str(q.resolve());identity[p]=sha(q)
overlay=a.out/'overlay.json';overlay.write_text(json.dumps({'Replace':rep}));exe=a.out/'relift.exe'
cmd=['go','-C',str(a.snapshot),'build','-overlay',str(overlay.resolve()),'-o',str(exe.resolve()),'./cmd/t2213'];subprocess.run(cmd,check=True)
emitted=a.out/'emitted';cmd2=[str(exe.resolve()),str(a.project_root/'out/wt-yield/out/lift/guest_image.bin'),str(inputs),str(emitted)];subprocess.run(cmd2,check=True)
assert len(list(emitted.glob('code_*/relift.json')))==465
synthetic=next(r for r in d['objects'] if r['member']=='guest_modules_synth.o');src=Path(synthetic['reference_source']);assert sha(src)==synthetic['source_sha256'];shutil.copyfile(src,a.out/'guest_modules_synth.s')
# Immutable input checks after replay; input changes invalidate the run.
for rel,h in d['references_sha256'].items():assert sha(a.project_root/rel)==h
for name,h in d['replay_inputs_sha256'].items():assert sha(inputs/name)==h
(a.out/'generation-receipt.json').write_text(json.dumps(dict(generator_commit=C,generator_blobs_sha256=identity,executable_sha256=sha(exe),commands=[cmd,cmd2],plan_sha256=sha(a.plan),outputs={str(p.relative_to(a.out)):sha(p) for p in emitted.rglob('*') if p.is_file()},synthetic_source_sha256=sha(a.out/'guest_modules_synth.s'),status='SOURCES_ONLY_OBJECT_COMPILE_AND_DIFF_GATES_PENDING'),indent=2)+'\n')
print('Generated source candidate only: compilation, exact site-delta checks, QEMU, ISA and final binding remain pending')
