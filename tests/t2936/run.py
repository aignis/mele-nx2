"""Integrate T2891 with unchanged, hash-pinned T2873 generated tree_step."""
from pathlib import Path
import argparse,subprocess,json,hashlib,tarfile,io,time,fcntl,resource
T2873='97d32e7dcedee9f8e0f36807e3376b13b533e35a'
HISTORICAL='3aaddf5876ceebf51df19b8449948d7ec2847fca'
EXPECTED={'tree.cpp':'4c9f86b6a711db7d6e766cc71cc0c4fb7d257d1607192d265ede4982b9c89df9','recomp_context.h':'a3ad878ece8951ea3908c703c7d7c6278cd0cef7b1dea19429fb4a859ac1bebf'}
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
def main():
 ap=argparse.ArgumentParser();ap.add_argument('--commit',required=True);ap.add_argument('--out',type=Path,required=True);a=ap.parse_args()
 resource.setrlimit(resource.RLIMIT_CORE,(0,0))
 git=['git','--git-dir=/mnt/v/masseffect/me1-sw2/.git']
 def blob(pin,path):return subprocess.check_output([*git,'show',pin+':'+path])
 out=a.out;out.mkdir(parents=True,exist_ok=False);source=out/'source';source.mkdir()
 paths=['runtime/cpp','tests/t2936','runtime/bare/hle_call.h']
 archive=subprocess.check_output([*git,'archive',a.commit,*paths])
 with tarfile.open(fileobj=io.BytesIO(archive)) as t:t.extractall(source,filter='data')
 provenance=[]
 for p in sorted(source.rglob('*')):
  if p.is_file():
   path=p.relative_to(source).as_posix();raw=blob(a.commit,path);assert p.read_bytes()==raw
   provenance.append(dict(path=path,commit=a.commit,source_sha256=sha(p),blob_sha256=hashlib.sha256(raw).hexdigest()))
 generated=Path('/mnt/v/masseffect/me1-sw2/out/t2873/generated')
 prior=Path('/mnt/v/masseffect/me1-sw2/out/t2873/execution.json')
 original=json.loads(prior.read_text())
 for name,expected in EXPECTED.items():
  p=generated/name;assert sha(p)==original['inputs'][name]==expected
  (source/name).write_bytes(p.read_bytes())
 context_blob=blob(HISTORICAL,'tests/t2548/historical/pkg/runtime/core/recomp_context.h')
 context=(source/'recomp_context.h').read_bytes()
 assert context.replace(b'\r\n',b'\n')==context_blob.replace(b'\r\n',b'\n')
 (source/'machine.h').write_bytes(blob(T2873,'tests/t2873/machine.h'))
 assert sha(source/'machine.h')=='259ef78a1cab5c6d0825c49f668112ba44c815e33216483df93b5621327fa493'
 # Preserve prior emission identity and generating source; never regenerate or edit tree.cpp.
 (out/'t2873-execution.json').write_bytes(prior.read_bytes())
 (out/'t2873-identity.json').write_bytes((generated.parent/'identity.json').read_bytes())
 (out/'t2873-corpus.go').write_bytes(blob(T2873,'tests/t2873/corpus.go'))
 inputs={p.relative_to(source).as_posix():sha(p) for p in source.rglob('*') if p.is_file()}
 binary=out/'qemu.elf';cc='/usr/lib/llvm-19/bin/clang++'
 cmd=[cc,'--target=aarch64-linux-gnu','--gcc-toolchain=/usr','-std=c++17','-O2','-static','-march=armv8-a','-nostdinc++','-nostdlib++','-fno-exceptions','-fno-rtti','-fno-strict-aliasing','-I'+str(source),'-I'+str(source/'runtime/bare'),'-I'+str(source/'runtime/cpp'),str(source/'runtime/cpp/hle_reentry.cpp'),str(source/'runtime/cpp/atexit_registry.cpp'),str(source/'tree.cpp'),str(source/'tests/t2936/bank.cpp'),'-lm','-o',str(binary)]
 p=subprocess.run(cmd,capture_output=True,text=True);(out/'build.log').write_text(p.stdout+p.stderr);assert p.returncode==0,p.stderr
 runs=[]
 with open('/home/icasula/qemu-bank.lock','a') as lock:
  fcntl.flock(lock,fcntl.LOCK_EX)
  for name in ['two','boundary','failure']:
   run=['qemu-aarch64-static','-cpu','max',str(binary),name]
   start=time.monotonic();p=subprocess.run(run,capture_output=True,text=True,timeout=60)
   (out/(name+'.log')).write_text(p.stdout+p.stderr)
   assert p.returncode==0,(name,p.stdout,p.stderr)
   assert 'PASS ' in p.stdout
   runs.append(dict(name=name,command=run,returncode=p.returncode,seconds=time.monotonic()-start))
 for path,h in inputs.items():assert sha(source/path)==h
 receipt=dict(task='T2936',status='PASS_DIRECTED_ATEXIT_REGISTRY',source_commit=a.commit,emitter_commit=T2873,generated_artifact=str(generated/'tree.cpp'),generated_inputs=EXPECTED,source_blob_checks=provenance,compiled_inputs_before_after=inputs,build_command=cmd,runs=runs,binary_sha256=sha(binary),limits=['Directed drain only; normal-exit connection pending T2934.','Guest callbacks are two unchanged emitted functions with fixture memory and unspecified argument registers controlled. No full boot or Switch validation.'])
 (out/'receipt.json').write_text(json.dumps(receipt,indent=2)+'\n');print(json.dumps({'status':receipt['status'],'runs':runs}))
if __name__=='__main__':main()
