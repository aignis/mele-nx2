"""Compile pinned flags and instruction-step paired banks; preserve all evidence."""
from pathlib import Path
import hashlib,json,subprocess,sys,datetime,time
W=Path(__file__).resolve().parents[2];R=Path('V:/masseffect/me1-sw2');O=R/'out/t2894';O.mkdir(exist_ok=True)
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
linux=lambda p:'/mnt/v/'+str(p.resolve()).replace('\\','/')[3:]
commit=subprocess.check_output(['git','rev-parse','HEAD'],cwd=W,text=True).strip();source={}
for directory in ['tests/t2894','tests/t2887']:
 for p in (W/directory).iterdir():
  if not p.is_file():continue
  rel=p.relative_to(W).as_posix();blob=subprocess.check_output(['git','show',commit+':'+rel],cwd=W);assert hashlib.sha256(blob).hexdigest()==sha(p),rel;source[rel]=sha(p)
A=O/'accepted-context';A.mkdir(exist_ok=True)
for name in ['guest_context.S','guest_context.h','guest_context_abi.h']:
 rel='runtime/bare/'+name;blob=subprocess.check_output(['git','show',commit+':'+rel],cwd=W);(A/name).write_bytes(blob);source[rel]=hashlib.sha256(blob).hexdigest()
subprocess.run([sys.executable,str(W/'tests/t2894/prepare.py')],check=True,cwd=W)
commands=[];runs=[];start=time.monotonic()
def command(label,args,expected=0,timeout=600):
 print(label,flush=True)
 with (O/(label+'.stdout')).open('wb') as out,(O/(label+'.stderr')).open('wb') as err:
  p=subprocess.run(['wsl','-d','Ubuntu','--',*args],stdout=out,stderr=err,timeout=timeout)
 row=dict(label=label,command=args,returncode=p.returncode,stdout_sha256=sha(O/(label+'.stdout')),stderr_sha256=sha(O/(label+'.stderr')));commands.append(row)
 assert p.returncode==expected,(label,p.returncode,(O/(label+'.stderr')).read_text()[-3000:])
 return (O/(label+'.stdout')).read_text()
common=['/usr/lib/llvm-19/bin/clang++','-std=c++17','-fno-strict-aliasing','--target=aarch64-linux-gnu','--gcc-toolchain=/usr','-nostdinc++','-nostdlib++','-fno-exceptions','-fno-rtti','-O2','-g','-static','-march=armv8.4-a','-I'+linux(O),'-I'+linux(A)]
command('build-oracle',['g++','-std=c++17','-O2','-g','-DGENERATE_ORACLE','-I'+linux(O),linux(O/'flags-bank.cpp'),'-o',linux(O/'oracle.elf')])
unit=json.loads(command('run-oracle',[linux(O/'oracle.elf'),linux(O/'oracle.bin')]).strip())
command('build-flags',common+[linux(O/'flags-bank.cpp'),linux(O/'shift-step.cpp'),'-o',linux(O/'flags.elf')])
flags=json.loads(command('qemu-flags',['qemu-aarch64-static','-cpu','max',linux(O/'flags.elf'),linux(O/'oracle.bin')]).strip());assert flags['cases']==unit['oracle_cases'];assert flags['result']=='PASS'
command('build-paired',common+[*[linux(O/n) for n in ['tree.cpp','bank.cpp','reference.S','bridge.S']],linux(A/'guest_context.S'),'-Wl,-Map,'+linux(O/'paired.map'),'-o',linux(O/'paired.elf')])
for n in range(2):
 label='qemu-paired-'+str(n);out=command(label,['qemu-aarch64-static','-cpu','max',linux(O/'paired.elf')]);rows=[json.loads(line) for line in out.splitlines()]
 assert rows[-1]==dict(result='EQUIVALENT',cases=1024),rows[-1]
 cps=[r for r in rows if 'point'in r];assert len(cps)==2048
 for r in cps:
  assert r['memory_differences']==0
  assert all(a==b for a,b in r['fields'].values()),r
 runs.append(dict(trace=str(O/(label+'.stdout')),trace_sha256=sha(O/(label+'.stdout')),checkpoints=len(cps),cases=1024))
assert runs[0]['trace_sha256']==runs[1]['trace_sha256']
# Native object audit is identical to T2887, against the new diagnostic executable.
s=(W/'tests/t2887/audit.py').read_text().replace('out/t2887','out/t2894').replace("R+'t2887/","R+'t2894/")
exec(compile(s,'T2887-native-object-audit','exec'),{})
receipt=dict(task='T2894',source_commit=commit,source_blobs=source,commands=commands,flag_bank=flags,paired_runs=runs,elapsed_seconds=time.monotonic()-start,utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),kind='DIFFERENTIAL_DIAGNOSTIC_WITH_NATIVE_REFERENCE_NOT_PRODUCT',result='PASS_DIRECTED_FLAGS_AND_1024_PAIRED_CASES',artifacts={p.name:dict(path=str(p),sha256=sha(p),bytes=p.stat().st_size) for p in O.iterdir() if p.is_file()})
(O/'receipt.json').write_text(json.dumps(receipt,indent=2)+'\n');print(json.dumps(dict(result=receipt['result'],flags=flags,runs=runs),indent=2),flush=True)
