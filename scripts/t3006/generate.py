"""Run pinned me-nx Russian code generation under Linux; game output stays outside Git."""
from pathlib import Path
import argparse,hashlib,json,os,subprocess,time
PIN='650e14ef109fb0d39bd68ba8d7af61fe459265b8'
XEX='4beb582540010b25032e3a51e4ce84a6fb1a9f381adddd8b2def0dc5d6bf715d'
def main():
 p=argparse.ArgumentParser();p.add_argument('--repo',type=Path,required=True);p.add_argument('--xex',type=Path,required=True);p.add_argument('--output',type=Path,required=True);p.add_argument('--skip-host',action='store_true');p.add_argument('--host-deps',type=Path);a=p.parse_args();a.output.mkdir(parents=True,exist_ok=True)
 def git(*args):return subprocess.check_output(['git','-C',str(a.repo),*args])
 sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
 assert git('rev-parse','HEAD').decode().strip()==PIN and not git('diff','--name-only')
 assert sha(a.xex)==XEX
 paths=['tools/build_host.sh','tools/edition.sh','tools/codegen.sh','editions/ru/edition.env'];sources=[]
 for name in paths:
  b=git('show',PIN+':'+name);assert (a.repo/name).read_bytes()==b;sources.append(dict(path=name,sha256=hashlib.sha256(b).hexdigest(),source_matches_blob=True))
 env=os.environ.copy();env.update(CC='/usr/lib/llvm-19/bin/clang',CXX='/usr/lib/llvm-19/bin/clang++',JOBS='3',BUILD_DIR='/home/icasula/me1-build/t3006/host',EDITION_XEX=str(a.xex))
 if a.host_deps:
  lib=a.host_deps/'usr/lib/x86_64-linux-gnu';env.update(PKG_CONFIG_PATH=str(lib/'pkgconfig'),LIBRARY_PATH=str(lib))
 commands=[];started=time.time();status='STARTED';error=None
 def run(cmd,name):
  commands.append(dict(command=cmd,log=name));
  with (a.output/name).open('w') as f:r=subprocess.run(cmd,cwd=a.repo,env=env,stdout=f,stderr=subprocess.STDOUT)
  if r.returncode:raise RuntimeError(name+': exit '+str(r.returncode))
 try:
  if not a.skip_host:
   run(['cmake','-S','sdk','-B',env['BUILD_DIR'],'-G','Ninja','-DCMAKE_BUILD_TYPE=Release','-DCMAKE_C_COMPILER='+env['CC'],'-DCMAKE_CXX_COMPILER='+env['CXX'],'-DCMAKE_CXX_FLAGS=-mssse3'],'host-configure.log')
   run(['bash','tools/build_host.sh'],'host-build.log')
  host=a.repo/'sdk/out/host/rexglue';assert host.is_file()
  # Stage on Linux: the upstream recipe creates symlinks unsupported by V:.
  run(['bash','tools/edition.sh','ru','stage'],'ru-stage.log')
  stage=a.repo/'out/edition-ru';game_root=stage/'assets/game_root';data=game_root/'default.xex'
  if not game_root.is_symlink():
   if data.is_symlink():
    assert data.resolve()==a.xex.resolve();data.unlink()
   assert not list(game_root.iterdir());game_root.rmdir();game_root.symlink_to(a.xex.parent)
  assert sha(data)==XEX
  generated=stage/'app/generated';target=a.output/'generated';target.mkdir(exist_ok=True)
  if not generated.exists():generated.symlink_to(target)
  assert generated.resolve()==target.resolve()
  run(['bash','tools/edition.sh','ru','codegen'],'ru-codegen.log')
  files=[p for p in generated.rglob('*') if p.is_file()];assert files
  assert list((generated/'default').glob('masseffect_recomp.*.cpp')) and (generated/'rexglue.cmake').is_file()
  artifacts=[dict(path=str(p.relative_to(generated)),bytes=p.stat().st_size,sha256=sha(p)) for p in files]
  (a.output/'generated-files.json').write_text(json.dumps(artifacts,indent=2)+'\n');status='RUSSIAN_CODEGEN_SUCCEEDED'
 except (RuntimeError,AssertionError,OSError) as exc:status='FAILED';error=str(exc)
 receipt=dict(task='T3006',status=status,error=error,source_commit=PIN,sources=sources,xex_sha256=XEX,commands=commands,elapsed_seconds=time.time()-started,host_sha256=sha(host) if 'host' in locals() and host.is_file() else None,host_build_skipped=a.skip_host,thor_used=False,limits=['Generation and upstream patch checks only; generated game code is never committed.','No NRO build or game execution; dependency source-to-object provenance is not globally accredited.'])
 (a.output/'generation-receipt.json').write_text(json.dumps(receipt,indent=2)+'\n');print(json.dumps(receipt));return 0 if status=='RUSSIAN_CODEGEN_SUCCEEDED' else 1
if __name__=='__main__':raise SystemExit(main())
