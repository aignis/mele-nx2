"""Seal indexed HLE candidate and its local evidence; never deploy."""
from pathlib import Path
import hashlib,json,shutil,subprocess
R=Path(__file__).resolve().parents[2];O=R/'out/t1173';D=Path('/mnt/v/masseffect/me1-sw2/out/t1173-hle');NAME='100-hle-indexed-ME1'
def sha(p):
 h=hashlib.sha256()
 with Path(p).open('rb') as f:
  for b in iter(lambda:f.read(1048576),b''):h.update(b)
 return h.hexdigest()
def copy(src,dst):
 dst.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(src,dst);assert sha(src)==sha(dst)
build=R/'runtime/switch'/('build-'+NAME);receipt=json.loads((O/'receipt.json').read_text());assert sha(R/'dist'/(NAME+'.nro'))==receipt['nro']['sha256']
receipt['source_commit']=subprocess.check_output(['git','rev-parse','HEAD'],cwd=R,text=True).strip()
receipt['source_diff_from84']=subprocess.check_output(['git','diff','--name-only','f3d2e32ab','HEAD'],cwd=R,text=True).splitlines()
receipt['functional_gate']=json.loads((O/'gate/results.json').read_text())
receipt['local_comparison']=json.loads((O/'comparison.json').read_text())
receipt['graphics_library']=dict(path='/home/icasula/e3-t964-graphics72-import/out/t964/libshadps4_videocore_sw2.a',sha256='e1cd06ea352e1a3db737113b9d58d9a149d66be18b1425ad254f55fabf35a145')
assert sha(receipt['graphics_library']['path'])==receipt['graphics_library']['sha256']
base=json.loads(Path('/home/icasula/e2-t1008-nro84/out/t1008/isa.json').read_text());current=json.loads((O/'isa.json').read_text())
normalize=lambda d: sorted((n,line.split('\t')[-1].strip()) for n,line in d['observed_sme_sve'])
assert not current['prohibited'] and normalize(base)==normalize(current)
receipt['isa']='PASS; 0 prohibited, same 25 inherited observations as 84'
receipt['corpus']='T22_TWO_CORE_CORPUS_PASS; 466 exact Switch objects; no translated C++'
receipt['hle_tests']='23 native cases, 11 indexed equivalences, dynamic FAST_HLE/shim, unknown imports, object wait, six T981 runs, bridge positive and two expected negatives'
receipt['ooz_scope']='unchanged decompressor; package corpus not rerun'
receipt['research_scope']='Direct task and 9634bfc4a followed; T1173 research report not found in shared docs/out; primary reference docs/reviews/20261129-fnvounce-mejoras-cpu.md'
(O/'receipt.json').write_text(json.dumps(receipt,indent=2)+'\n')
for src,name in [(R/'dist'/(NAME+'.nro'),NAME+'.nro'),(build/(NAME+'-nx2.elf'),NAME+'.elf'),(build/(NAME+'.map'),NAME+'.map'),(R/'dist'/(NAME+'.build.json'),NAME+'.build.json')]:copy(src,D/name)
for rel in receipt['source_diff_from84']:copy(R/rel,D/'sources'/rel)
for name in ['receipt.json','comparison.json','build-command.json','compile-dry.log','run-build.log','check-nro.log','isa.log','isa.json']:copy(O/name,D/'evidence'/name)
for folder in ['contracts','object-waits','reentry-tls']:
 for p in (O/folder).rglob('*'):
  if p.is_file():copy(p,D/'evidence'/folder/p.relative_to(O/folder))
for label in ['control','candidate']:
 for p in (O/'gate'/(label+'-run')).rglob('*'):
  if p.is_file():copy(p,D/'evidence/gate'/(label+'-run')/p.relative_to(O/'gate'/(label+'-run')))
for name in ['build.json','results.json']:copy(O/'gate'/name,D/'evidence/gate'/name)
for name in ['control','qemu.log','build.log','receipt.json','production_libc.c','sw_libc_shims.c']:copy(R/'out/t920'/name,D/'evidence/indexed'/name)
for name in ['sw_libc_shims.o','lift_dispatch.o','sw_libc_shims.c']:copy(build/name,D/'payload'/name)
guide='Candidata HLE indexada sobre el NRO 84. FAST_HLE=1; tier2=0; esperas por objeto y fallback conservados.\nNRO local sin FTP ni prueba fisica. No promover como mejora seleccionada: un solo par QEMU, sin calibracion A/A y con auditoria ISA concurrente.\nControl/candidata pasan 30->150 con captura sellada. El banco usa VC mock y audio silencioso; no acredita renderer/audio Horizon.\nReproducir: tests/hle/run_contracts.py, run_object_waits.py, runtime/host/run_hle_indexed.py, tests/hle_reentry/run.py, tests/hle/build_gate.py y run_gate.py; composicion tests/hle/compose_indexed.py.\nPartir del productor WSL /home/icasula/e1-spin-fastpath/src; integration/me1 conservada. Revision y prueba fisica pendientes.\n'
(D/'guia.txt').write_text(guide)
files={str(p.relative_to(D)):dict(bytes=p.stat().st_size,sha256=sha(p)) for p in D.rglob('*') if p.is_file() and p.name!='manifest.json' and 'binary-evidence' not in p.parts}
(D/'manifest.json').write_text(json.dumps(dict(source_commit=receipt['source_commit'],files=files,FTP=False),indent=2)+'\n')
print('SEALED',len(files),'files',receipt['source_commit'],receipt['nro'],flush=True)
