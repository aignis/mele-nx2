"""Compile committed single-object variant and run frozen I02 ABI/lifecycle banks."""
from pathlib import Path
import subprocess,os,json,hashlib,shutil,time
H=Path(__file__).resolve().parent;repo=H.parents[1];R=Path('/mnt/v/masseffect/me1-sw2');O=R/'out/night-20261201/packed-cache-asm';Q=R/'out/night-20261201/quota-native';B=R/'out/night-20261201/indirect-counter';T=Path('/tmp/me1-build/t1841');T.mkdir(exist_ok=True,parents=True)
meta=(repo/'.git').read_text().strip()[8:].replace('V:/','/mnt/v/').replace('C:/','/mnt/c/');os.environ['GIT_DIR']=meta;os.environ['GIT_WORK_TREE']=str(repo)
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def read(p):return json.loads(Path(p).read_text('utf-8-sig'))
def put(p,j):p.write_text(json.dumps(j,indent=2)+'\n')
results=[]
def run(n,cmd):
 p=subprocess.run(list(map(str,cmd)),capture_output=True,text=True,timeout=60);(O/(n+'.log')).write_text(p.stdout+p.stderr);results.append(dict(name=n,command=list(map(str,cmd)),rc=p.returncode));print(n,p.returncode,(p.stdout+p.stderr)[-600:],flush=True);assert p.returncode==0,n
assert all(shutil.disk_usage(p).free>40*1024**3 for p in ['/mnt/c','/mnt/v','/tmp'])
commit=subprocess.check_output(['git','rev-parse','HEAD'],text=True).strip();assert read(O/'precompile-remote.json')['remote_sha']==commit
flags=read(Q/'bare_dispatch_guest.o.receipt.json')['command'];flags=flags[:flags.index('-c')];flags=[f for f in flags if not f.startswith('-I')]+['-I'+str(H)]
wrapper=R.parent/'wt-e1-native-compose/scripts/compile_with_receipt.py'
for mode in ['OFF','ON']:
 obj=T/(mode+'.o');run('compile-'+mode,['python3',wrapper,'--object',obj,'--output-receipt',O/(mode+'.receipt.json'),'--source-repo',repo,'--source-commit',commit,'--source','scripts/t1841/candidate.S='+str(H/'candidate.S'),'--header','scripts/t1841/guest_context_asm.h='+str(H/'guest_context_asm.h'),'--',*flags,'-DLIFT_INDIRECT_PACKED_CACHE='+str(int(mode=='ON')),'-c',H/'candidate.S','-o',obj]);shutil.copy2(obj,O/(mode+'.o'))
 run('isa-'+mode,['python3',R/'out/isa-candidate-runner/templates/audit.py',obj,O/(mode+'.isa.json')])
 # Debug filenames differ; compare all allocated bytes plus relocation output separately.
 for sec in ['.text','.bss']:
  for tag,path in [('parent',Q/'bare_dispatch_guest.o'),('off',T/'OFF.o')]:
   run('dump-'+tag+sec,['/opt/devkitpro/devkitA64/bin/aarch64-none-elf-objcopy','--dump-section',sec+'='+str(T/(tag+sec)),path,T/(tag+'-copy.o')])
  if mode=='OFF' and sec=='.text':assert (T/('parent'+sec)).read_bytes()==(T/('off'+sec)).read_bytes()
# Frozen C/runtime adapters inherited from exact I02 banks, not production edits.
P=Path('/home/icasula/e1-t1446-terminal-runtime');S=P/'runtime/switch/source'
assert sha(S/'lift_threads.c')==read(Q/'production-provider.json')['sha256']
base=['-static','-no-pie','-O2','-pthread','-ffunction-sections','-fdata-sections','-DME1_HOST_BENCH','-DLIFT_INDIRECT_CACHE','-DLIFT_INDIRECT_PACKED_CACHE=1','-I'+str(S),'-I'+str(P/'runtime/bare'),'-I'+str(H),'-I'+str(Q),'-I'+str(R/'out/night-20261201/immutable-fastpath')]
# Four full NZCV patterns, all SIMD and preserved GPR, CALL/JMP, native/cooperative quota, nested callbacks and real cooperative switch.
c=(Q/'candidate.c').read_text();f=(B/'cache-fixture.S').read_text()
for v in ['a','0','f','5']:
 (O/'state.c').write_text(c.replace('0xa0000000','0x'+v+'0000000'));(O/'state.S').write_text(f.replace('0xa000','0x'+v+'000'))
 run('build-state-'+v,['aarch64-linux-gnu-gcc',*base,O/'state.c',P/'runtime/bare/guest_context.c',Q/'context.S',O/'state.S',H/'candidate.S',R/'out/night-20261201/indirect-hash/dispatch_gen.o','-Wl,--gc-sections','-o',T/('state-'+v)])
 run('state-'+v,['qemu-aarch64-static','-cpu','max',T/('state-'+v)])
for src,name in [('routes.c','routes'),('software-flags.c','software-flags')]:
 deps=[B/'routes-fixture.S'] if name=='routes' else [Q/'context.S',B/'cache-fixture.S']
 run('build-'+name,['aarch64-linux-gnu-gcc',*base,'-Wl,-Ttext-segment=0x50000000',Q/src,P/'runtime/bare/guest_context.c',*deps,H/'candidate.S',R/'out/night-20261201/indirect-hash/dispatch_gen.o','-Wl,--gc-sections','-o',T/name])
 for args in ([[],['on']] if name=='routes' else [[]]):run(name+('-ON' if args else '-OFF'),['qemu-aarch64-static','-cpu','max',T/name,*args])
put(O/'bank-results.json',dict(task='T1841',status='PASS_QEMU_BOUNDED',tests=results,inputs={str(p):sha(p) for p in [H/'candidate.S',H/'guest_context_asm.h',Q/'candidate.c',Q/'routes.c',Q/'software-flags.c',B/'cache-fixture.S',B/'routes-fixture.S',S/'lift_threads.c',R/'out/night-20261201/indirect-hash/dispatch_gen.o']},limits=['Linux TLS fixture; Switch instructions audited separately','QEMU not physical weak-order stress','full final ELF layout/lifetime/startup gates pending']))
