"""Compose exact72 + T881 + importer/progress T964 + Audio3d T948 using sealed inputs; no guest/runtime compilation."""
from pathlib import Path
import hashlib,json,os,shutil,subprocess,sys
R=Path(__file__).resolve().parents[1];O=R/'out/t965';NAME='83-import-progress-audio-ME1'
BASE=Path('/home/icasula/e2-t72-all-in-one');BUILD=R/'runtime/switch'/('build-'+NAME)
def sha(p):
 h=hashlib.sha256()
 with Path(p).open('rb') as f:
  for b in iter(lambda:f.read(1048576),b''):h.update(b)
 return h.hexdigest()
def save(p,v):p.write_text(json.dumps(v,indent=2)+'\n')
def run(cmd,log,cwd=R,env=None):
 with (O/log).open('w') as f:subprocess.run(cmd,cwd=cwd,env=env,stdout=f,stderr=subprocess.STDOUT,check=True)
def main():
 assert shutil.disk_usage('/mnt/c').free>=20_000_000_000
 O.mkdir(parents=True,exist_ok=True)
 before_space=shutil.disk_usage('/mnt/c').free
 assert not subprocess.check_output(['git','status','--porcelain'],cwd=R),'commit recipe first'
 prior=json.loads((BASE/'out/t72/delivery.json').read_text());assert prior['source_commit'].startswith('885e9288')
 t881path=Path('/home/icasula/e3-t964-graphics72-import/out/t964/delivery.json');t881=json.loads(t881path.read_text());lib=Path(t881['library'])
 assert sha(lib)==t881['sha256']=='e1cd06ea352e1a3db737113b9d58d9a149d66be18b1425ad254f55fabf35a145'
 for row in t881['objects']:assert sha(t881path.parent/row['object'])==row['sha256']
 assert not subprocess.check_output(['git','diff','4f10f627','HEAD','--','renderer'],cwd=R)
 assert not subprocess.check_output(['git','diff','26ef8a3f','HEAD','--','runtime'],cwd=R)
 src=BASE/'runtime/switch/build-72-all-in-one-ME1';BUILD.mkdir(exist_ok=True)
 assert not list(BUILD.glob('*.o')),'fresh build directory required'
 for p in src.iterdir():
  if p.is_file() and p.suffix not in ['.elf','.map','.nro','.nacp']:shutil.copy2(p,BUILD/p.name)
 for n in ['lift-gen','pd3-gen','codex-imports']:
  dest=R/'out'/n
  if not dest.exists():dest.symlink_to(BASE/'out'/n,target_is_directory=True)
 rsp=BASE/'out/t72/switch-corpus.rsp'
 (R/'out'/(NAME+'-objects-lift-elf.rsp')).write_bytes(rsp.read_bytes())
 original={p.name:sha(p) for p in BUILD.glob('*.o')}
 audio=Path('/home/icasula/e1-t948-audio3d-abi/out/t948/delivery/lift_audio3d.o')
 assert sha(audio)=='169df5b13fa4c31ced32828666f07a603fab28833a66cb8931fd531aa2906a5d'
 shutil.copy2(audio,BUILD/'lift_audio3d.o')
 before={p.name:sha(p) for p in BUILD.glob('*.o')}
 assert [k for k in before if before[k]!=original[k]]==['lift_audio3d.o']
 save(O/'original72-objects.json',original);save(O/'before-objects.json',before)
 env=os.environ.copy();env.update(DEVKITPRO='/opt/devkitpro',DEVKITA64='/opt/devkitpro/devkitA64',MALLOC_ARENA_MAX='2',T701_CORPUS_RECEIPT=str(BASE/'out/t72/corpus-overlay.json'))
 env['PATH']='/opt/devkitpro/tools/bin:/opt/devkitpro/devkitA64/bin:'+env['PATH']
 flags=['GFX=1','GFX_BACKEND=videocore','GFX_TARGET='+NAME,'ME1_AUDIO=1','HEAP=1','NORING=1','ME1_NATIVE_2CORE=1','T73_SIX_CORE=1','DEFINES=-MD -DLIFT_NOLOG -DME1_FAST_HLE=1','VIDEOCORE_LIB='+str(lib),'SWITCH_CORPUS_RSP='+str(rsp)]
 cmd=['make','MAKE=make '+' '.join('-o '+n for n in sorted(before)),'-f','Makefile.runtime-lift','-j2',*flags,'build-'+NAME,'dist']
 save(O/'link-command.json',dict(command=cmd,env={k:env[k] for k in ['DEVKITPRO','DEVKITA64','PATH','MALLOC_ARENA_MAX','T701_CORPUS_RECEIPT']}))
 # New task/name has no prior link products: run-link is necessarily clean.
 assert not (R/'dist'/(NAME+'.nro')).exists()
 run(cmd,'run-link.log',R/'runtime/switch',env)
 after={p.name:sha(p) for p in BUILD.glob('*.o')};assert before==after
 save(O/'after-objects.json',after);assert sha(lib)==t881['sha256']
 nro=R/'dist'/(NAME+'.nro');elf=BUILD/(NAME+'-nx2.elf')
 run(['python3','scripts/check_nro.py',str(nro),str(elf)],'check-nro.log')
 run(['python3','scripts/e2_audit_09_isa.py',str(elf),str(O/'isa.json')],'isa.log')
 receipt=dict(task='T965',status='LINK_CHECK_NRO_ISA_PASS_QEMU_PENDING',source_commit=subprocess.check_output(['git','rev-parse','HEAD'],cwd=R,text=True).strip(),base=prior['source_commit'],delta='69987ca365bbe8ece89c9e95bd135e8f738bf9a0',name=NAME,
  nro=dict(path=str(nro),sha256=sha(nro),bytes=nro.stat().st_size,build_id=nro.read_bytes()[0x40:0x50].hex()),elf=dict(path=str(elf),sha256=sha(elf)),
  library=dict(path=str(lib),sha256=sha(lib),receipt_sha256=sha(t881path),objects=t881['objects']),
  configuration=flags,corpus_rsp=dict(path=str(rsp),sha256=sha(rsp)),overlay_receipt_sha256=sha(BASE/'out/t72/corpus-overlay.json'),
  inherited_runtime_objects=len(before)-1,runtime_objects_unchanged=False,audio_object_sha256=sha(audio),audio_commit='26ef8a3f',graphics_commit='4f10f627',runtime_identity='Exact72 runtime objects except sealed T948 Audio3d, including original LIFT_NAME banner; session identity reads final new NRO build ID.',
  check_nro='PASS',isa='PASS',review='PENDING_SINGLE_REVIEW_BEFORE_FTP',FTP=False,T882=False,CPU_optimizations=False,clocks_changed=False,physical_validation=False,
  limitations=['QEMU CPU/HLE VC mock does not validate the Switch renderer or physical image OOM recovery.','Candidate adds diagnostics; no demonstrated physical OOM solution.'],
  c_free_before=before_space,c_free_after=shutil.disk_usage('/mnt/c').free)
 save(O/'receipt.json',receipt);print(receipt['status'],receipt['nro'],flush=True)
if __name__=='__main__':main()
