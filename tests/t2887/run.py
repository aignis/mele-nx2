"""Rebuild the diagnostic pair and require the reproducible first-case divergence."""
from pathlib import Path
import hashlib,json,subprocess,sys,datetime,time
W=Path(__file__).resolve().parents[2];R=Path('V:/masseffect/me1-sw2');O=R/'out/t2887'
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
linux=lambda p:'/mnt/v/'+str(p.resolve()).replace('\\','/')[3:]
commit=subprocess.check_output(['git','rev-parse','HEAD'],cwd=W,text=True).strip()
source={};normalization={}
O.mkdir(exist_ok=True)
A=O/'accepted-context';A.mkdir(exist_ok=True)
paths=[*sorted((W/'tests/t2887').glob('*')),W/'runtime/bare/guest_context.S',W/'runtime/bare/guest_context.h',W/'runtime/bare/guest_context_abi.h']
for p in paths:
 if not p.is_file():continue
 rel=p.relative_to(W).as_posix();blob=subprocess.check_output(['git','show',commit+':'+rel],cwd=W)
 if rel.startswith('runtime/'):
  (A/p.name).write_bytes(blob);source[rel]=hashlib.sha256(blob).hexdigest();normalization[rel]=dict(worktree_sha256=sha(p),compiled_blob_sha256=source[rel])
 else:
  assert hashlib.sha256(blob).hexdigest()==sha(p),rel
  source[rel]=sha(p)
subprocess.run([sys.executable,str(W/'tests/t2887/prepare.py')],check=True,cwd=W)
old=json.loads((R/'out/t2873/execution.json').read_text())['inputs']
for name in ['tree.cpp','machine.h','recomp_context.h']:assert sha(O/name)==old[name],name
old_identity=json.loads((R/'out/t2873/identity.json').read_text())
accepted=json.loads((R/'out/t2643/identity.json').read_text())
selected={}
for name in ['code_245','code_386']:
 p=R/'out/t2354-f41/sources'/(name+'.s');assert sha(p)==old_identity['corpus'][p.name]
 obj=R/'out/t2354-f41/thor'/(name+'.o');key=linux(obj);assert sha(obj)==accepted['selected']['switch'][key]
 selected[name]=dict(source_sha256=sha(p),selected_object_sha256=sha(obj),accepted_identity_sha256=sha(R/'out/t2643/identity.json'))
cmd=['/usr/lib/llvm-19/bin/clang++','-std=c++17','-fno-strict-aliasing','--target=aarch64-linux-gnu','--gcc-toolchain=/usr','-nostdinc++','-nostdlib++','-fno-exceptions','-fno-rtti','-O2','-g','-static','-march=armv8.4-a','-I'+linux(O),'-I'+linux(A),*[linux(O/n) for n in ['tree.cpp','bank.cpp','reference.S','bridge.S']],linux(A/'guest_context.S'),'-Wl,-Map,'+linux(O/'paired.map'),'-o',linux(O/'paired.elf')]
start=time.monotonic();p=subprocess.run(['wsl','-d','Ubuntu','--',*cmd],capture_output=True);(O/'build.log').write_bytes(p.stdout+p.stderr);assert p.returncode==0,(O/'build.log').read_text()
runs=[]
for n in range(2):
 run=['qemu-aarch64-static','-cpu','max',linux(O/'paired.elf')]
 p=subprocess.run(['wsl','-d','Ubuntu','--',*run],capture_output=True,timeout=90)
 suffix='' if n==0 else '-repeat';(O/('trace'+suffix+'.jsonl')).write_bytes(p.stdout);(O/('qemu'+suffix+'.stderr')).write_bytes(p.stderr)
 assert p.returncode==2,p.returncode
 rows=[json.loads(line) for line in p.stdout.splitlines()];result=rows[-1]
 assert result==dict(result='DIVERGENCE',case=0,differences=3),result
 checkpoints=[r for r in rows if 'point'in r]
 assert [r['point'] for r in checkpoints]==['child_return','parent_return']
 for r in checkpoints:
  assert r['memory_differences']==0
  fields=r['fields'];mismatch=[name for name,(a,b) in fields.items() if a!=b]
  assert mismatch==(['pf'] if r['point']=='child_return' else ['pf','af']),mismatch
  assert fields['pf']==[1,0]
 runs.append(dict(command=run,returncode=p.returncode,trace_sha256=hashlib.sha256(p.stdout).hexdigest(),stderr_sha256=hashlib.sha256(p.stderr).hexdigest()))
assert runs[0]['trace_sha256']==runs[1]['trace_sha256']
receipt=dict(task='T2887',source_commit=commit,source_blobs=source,worktree_normalization=normalization,accepted_selection=selected,build_command=cmd,runs=runs,elapsed_seconds=time.monotonic()-start,utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),kind='DIFFERENTIAL_DIAGNOSTIC_MIXED_NATIVE_REFERENCE_AND_CPP_NOT_PRODUCT',result='FIRST_CHECKPOINT_DIVERGENCE_CASE_0',artifacts={n:dict(path=str(O/n),sha256=sha(O/n),bytes=(O/n).stat().st_size) for n in ['paired.elf','paired.map','trace.jsonl','trace-repeat.jsonl','inputs.json','build.log']})
(O/'receipt.json').write_text(json.dumps(receipt,indent=2)+'\n');print(json.dumps(receipt['artifacts'],indent=2))
