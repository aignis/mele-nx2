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
 paths=['runtime/cpp','tests/t2896','runtime/bare/hle_call.h']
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
 cmd=[cc,'--target=aarch64-linux-gnu','--gcc-toolchain=/usr','-std=c++17','-O2','-static','-march=armv8-a','-nostdinc++','-nostdlib++','-fno-exceptions','-fno-rtti','-fno-strict-aliasing','-I'+str(source),'-I'+str(source/'runtime/bare'),'-I'+str(source/'runtime/cpp'),str(source/'runtime/cpp/hle_reentry.cpp'),str(source/'tree.cpp'),str(source/'tests/t2896/bank.cpp'),'-lm','-o',str(binary)]
 p=subprocess.run(cmd,capture_output=True,text=True);(out/'build.log').write_text(p.stdout+p.stderr);assert p.returncode==0,p.stderr
 runs=[]
 with open('/home/icasula/qemu-bank.lock','a') as lock:
  fcntl.flock(lock,fcntl.LOCK_EX)
  for name,arg in [('positive',[]),('negative-unresolved',['missing'])]:
   run=['qemu-aarch64-static','-cpu','max',str(binary),*arg];start=time.monotonic()
   p=subprocess.run(run,capture_output=True,text=True,timeout=30)
   (out/(name+'.log')).write_text(p.stdout+p.stderr)
   runs.append(dict(name=name,command=run,returncode=p.returncode,seconds=time.monotonic()-start))
   if arg:
    assert p.returncode!=0 and 'generated dispatcher unresolved PC pc=deadbeef' in p.stderr,p.stderr
    continue
   assert p.returncode==0,(p.stdout,p.stderr)
   rows=[json.loads(line[6:]) for line in p.stdout.splitlines() if line.startswith('TRACE ')]
   (out/'trace.jsonl').write_text(''.join(json.dumps(r,sort_keys=True)+'\n' for r in rows))
   expected=[0x1753e00+n for n in (0x10,0x11,0x14,0x15,0x16,0x1a,0x1d,0x1f,0x23,0x26,0x2a,0x2d,0x30,0x32,0x50,0x54,0x55,0x56)]
   for depth in (1,2):
    pcs=[int(r['pc'],16) for r in rows if r['event']=='guest-step' and r['callback_depth']==depth]
    assert pcs==expected,(depth,pcs)
   resumed=[r for r in rows if r['event']=='callback-return-to-hle']
   assert [(int(r['pc'],16),int(r['value'],16),r['hle_depth'],r['callback_depth']) for r in resumed]==[(0x300000,0x6543,2,1),(0x400000,1,1,0)]
   assert all(r['pc']==r['next'] for r in resumed)
   assert all(int(r['fs'],16)==0x441b331b221b111b for r in rows)
   assert rows[-1]['event']=='root-return' and int(rows[-1]['value'],16)==0x123456789abcdef0
 for path,h in inputs.items():assert sha(source/path)==h
 receipt=dict(task='T2896',status='PASS_EMITTED_CALLBACK_TO_HLE',source_commit=a.commit,adapter_origin='0fa5558172bba6ef1a037911864c285a897b1481',emitter_commit=T2873,generated_artifact=str(generated/'tree.cpp'),generated_inputs=EXPECTED,source_blob_checks=provenance,compiled_inputs_before_after=inputs,context_transform='Generated T2873 header is CRLF, historical blob LF; normalized contents equal, raw hashes recorded separately.',context_blob_sha256=hashlib.sha256(context_blob).hexdigest(),machine_header_sha256=sha(source/'machine.h'),build_command=cmd,toolchain=subprocess.check_output([cc,'--version'],text=True),runs=runs,events=len(rows),guest_steps=36,callbacks=2,callback_returns=resumed,binary_sha256=sha(binary),trace_sha256=sha(out/'trace.jsonl'),limits=['Original T2873 emitter and flags unchanged; test shows connection, not full ISA or flag parity.','Emitted parent takes nonzero HLE-return epilogue path; selected tree contains other unexercised instructions.','Synthetic HLE providers, real generated guest CALL/RET and dispatcher; no ARM fallback.','FS is a preserved pattern, no dereferenced TLS, fibers or Switch execution.','Production renderer capture/invalidation hooks remain outside this integration bank.'])
 (out/'receipt.json').write_text(json.dumps(receipt,indent=2)+'\n');print(json.dumps({k:receipt[k] for k in ('status','events','guest_steps','callbacks','callback_returns')}))
if __name__=='__main__':main()
