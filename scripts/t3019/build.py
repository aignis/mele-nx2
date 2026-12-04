"""Incremental local Switch 2 build of the existing Russian me-nx target (WSL)."""
from pathlib import Path
import argparse,hashlib,json,os,subprocess,time

def main():
 p=argparse.ArgumentParser();p.add_argument('--phase',choices=['unit','sdk','full','collect'],required=True);p.add_argument('--output',type=Path,required=True);a=p.parse_args();a.output.mkdir(exist_ok=True,parents=True)
 build=Path('/home/icasula/me1-build/t3019/ru');repo=Path('/home/icasula/e3-masseffect-nx');env=os.environ.copy();env['DEVKITPRO']='/opt/devkitpro';sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
 pin=subprocess.check_output(['git','-C',str(repo),'rev-parse','HEAD']).decode().strip();assert pin=='36da2d50b1f87aea0d88e16c25155397ad1affb4'
 assert not subprocess.check_output(['git','-C',str(repo),'diff','--name-only'])
 command={'unit':['ninja','-C',str(build),'-j','1','CMakeFiles/masseffect_recomp.dir/generated/default/masseffect_recomp.0.cpp.obj'],'sdk':['cmake','--build',str(build),'--target','rexruntime','rexgpu-xenos','-j','2'],'full':['cmake','--build',str(build),'--target','masseffect','-j','2']}.get(a.phase)
 # This snapshots immutable generated inputs before and after the actual build.
 manifest=Path('/mnt/v/masseffect/me1-sw2/out/t3006/generated-files.json');rows=json.loads(manifest.read_text());generated=repo/'out/edition-ru/app/generated'
 for r in rows:assert sha(generated/r['path'])==r['sha256']
 start=time.time();rc=None
 if command:
  with (a.output/(a.phase+'-build.log')).open('w') as f:rc=subprocess.run(command,env=env,stdout=f,stderr=subprocess.STDOUT).returncode
 for r in rows:assert sha(generated/r['path'])==r['sha256']
 db=json.loads((build/'compile_commands.json').read_text());objects=[]
 import shlex
 for c in db:
  argv=shlex.split(c['command']);target=Path(c['directory'])/argv[argv.index('-o')+1]
  if target.is_file():objects.append(dict(source=c['file'],source_sha256=sha(Path(c['file'])),object=str(target),object_bytes=target.stat().st_size,object_sha256=sha(target),command=c['command']))
 (a.output/'compiled-objects.json').write_text(json.dumps(objects,indent=2)+'\n')
 libs=[dict(path=str(p),bytes=p.stat().st_size,sha256=sha(p)) for p in (a.output/'sdk-libs').glob('*.a')]
 receipt=dict(task='T3019',phase=a.phase,command=command,returncode=rc,elapsed_seconds=time.time()-start,fork_commit=pin,generated_files_verified=len(rows),objects=len(objects),libraries=libs,compiler='/opt/devkitpro/devkitA64/bin/aarch64-none-elf-g++',toolchain=str(repo/'tools/switch2/switch2-gcc.cmake'),driver='/opt/devkitpro/portlibs/switch2/lib/libouncevk.a',thor_used=False,limits=['Object hashes and configured commands retained; complete per-header source-to-object provenance is not accredited.','No physical execution; compiler success alone does not establish game correctness.'])
 (a.output/(a.phase+'-receipt.json')).write_text(json.dumps(receipt,indent=2)+'\n');print(json.dumps(receipt));return rc or 0
if __name__=='__main__':raise SystemExit(main())
