from pathlib import Path
import subprocess,os,json,hashlib,shutil,struct,datetime
R=Path('/mnt/v/masseffect/me1-sw2');O=R/'out/night-20261201/indirect-cache-two-way';P=R/'out/night-20261201/packed-cache-asm';Q=R/'out/night-20261201/quota-native';B=R/'out/night-20261201/indirect-counter';T=Path('/tmp/me1-build/t1870');T.mkdir(exist_ok=True,parents=True)
def read(p):return json.loads(p.read_text('utf-8-sig'))
def put(p,j):p.write_text(json.dumps(j,indent=2)+'\n')
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
results=[]
def run(n,cmd,expect=0):
 p=subprocess.run(list(map(str,cmd)),capture_output=True,text=True,timeout=90,cwd=T);(O/(n+'.log')).write_text(p.stdout+p.stderr);results.append(dict(name=n,rc=p.returncode,command=list(map(str,cmd)),expected=expect));print(n,p.returncode,flush=True)
 if expect==0:assert p.returncode==0,(n,(p.stdout+p.stderr)[-1800:])
 else:assert p.returncode!=0,n
 return p
assert all(shutil.disk_usage(p).free>40*1024**3 for p in ['/mnt/c','/mnt/v','/tmp'])
put(O/'preflight.json',{'utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),'free_bytes':{p:shutil.disk_usage(p).free for p in ['/mnt/c','/mnt/v','/tmp']}})
commit=read(O/'publication.json')['commit'];repo='/home/icasula/e1-spin-fastpath/src'
flags=read(P/'ON.receipt.json')['command'];flags=flags[:flags.index('-c')];flags=[f for f in flags if not f.startswith('-I')]+['-I'+str(O),'-DLIFT_INDIRECT_HIT_PROLOGUE=1']
wrapper=R.parent/'wt-e1-native-compose/scripts/compile_with_receipt.py'
for mode,defs in [('OFF',[]),('ON',['-DLIFT_INDIRECT_TWO_WAY=1']),('STATS-OFF',['-DLIFT_INDIRECT_STATS']),('STATS-ON',['-DLIFT_INDIRECT_STATS','-DLIFT_INDIRECT_TWO_WAY=1']),('UNPACKED-OFF',['-ULIFT_INDIRECT_PACKED_CACHE','-DLIFT_INDIRECT_PACKED_CACHE=0']),('UNPACKED-ON',['-ULIFT_INDIRECT_PACKED_CACHE','-DLIFT_INDIRECT_PACKED_CACHE=0','-DLIFT_INDIRECT_TWO_WAY=1'])]:
 run('compile-'+mode,['python3',wrapper,'--object',T/(mode+'.o'),'--output-receipt',O/(mode+'.receipt.json'),'--source-repo',repo,'--source-commit',commit,'--source','out/night-20261201/indirect-cache-two-way/candidate.S='+str(O/'candidate.S'),'--header','out/night-20261201/indirect-cache-two-way/guest_context_asm.h='+str(O/'guest_context_asm.h'),'--',*flags,*defs,'-c',O/'candidate.S','-o',T/(mode+'.o')]);shutil.copy2(T/(mode+'.o'),O/(mode+'.o'))
ns={};exec((R/'out/139-no-stack-dmb/startup-dossier-t1750.py').read_text().split("base=R/'133-savedata")[0],ns)
def equal(a,b):
 x,xs,xy,_=ns['read'](a);y,ys,yy,_=ns['read'](b)
 for n,s in xs.items():
  if s[2]&2:
   t=ys[n];assert s[1:4]==t[1:4] and s[5:]==t[5:],n
   if s[1]!=8:assert x[s[4]:s[4]+s[5]]==y[t[4]:t[4]+t[5]],n
 # Assembler local mapping symbols and file symbol values may differ only outside allocated sections.
 keep=lambda sy:{n:v for n,v in sy.items() if not n.startswith('$') and n not in ['candidate.S']}
 assert keep(xy)==keep(yy)
 tool='/opt/devkitpro/devkitA64/bin/aarch64-none-elf-readelf'
 def rel(p):return subprocess.check_output([tool,'-rW',str(p)],text=True).split("Relocation section '.rela.text'")[1].split('Relocation section')[0].split('entries:\n')[1]
 assert rel(a)==rel(b)
for a,b in [(R/'out/night-20261201/indirect-hit-prologue/ON.o',O/'OFF.o'),(O/'STATS-OFF.o',O/'STATS-ON.o'),(O/'UNPACKED-OFF.o',O/'UNPACKED-ON.o')]:equal(a,b)
put(O/'object-equivalence.json',{'status':'PASS_ALLOCATED_SYMBOLS_TEXT_RELOCATIONS','OFF_matches_I07_selected_ON':True,'STATS_ON_unchanged':True,'unpacked_unchanged':True,'parent_object_sha256':sha(R/'out/night-20261201/indirect-hit-prologue/ON.o')})
run('isa-ON',['python3',R/'out/isa-candidate-runner/templates/audit.py',O/'ON.o',O/'ON.isa.json'])
(O/'ON-disassembly.txt').write_bytes(subprocess.check_output(['/opt/devkitpro/devkitA64/bin/aarch64-none-elf-objdump','-dr',str(O/'ON.o')]))
S=Path('/home/icasula/e1-t1446-terminal-runtime/runtime/switch/source');H=S.parent.parent/'bare'
assert sha(S/'lift_threads.c')==read(Q/'production-provider.json')['sha256']
base=['-static','-no-pie','-O2','-pthread','-ffunction-sections','-fdata-sections','-DME1_HOST_BENCH','-DLIFT_INDIRECT_CACHE','-DLIFT_INDIRECT_PACKED_CACHE=1','-DLIFT_INDIRECT_HIT_PROLOGUE=1','-I'+str(S),'-I'+str(H),'-I'+str(O),'-I'+str(Q),'-I'+str(R/'out/night-20261201/immutable-fastpath')]
# These are frozen real production-provider fixtures, not a synthetic resolver.
for mode in ['OFF','ON']:
 defs=['-DLIFT_INDIRECT_TWO_WAY='+str(int(mode=='ON'))]
 for v in ['a','0','f','5']:
  (T/'state.c').write_text((Q/'candidate.c').read_text().replace('0xa0000000','0x'+v+'0000000'))
  (T/'state.S').write_text((B/'cache-fixture.S').read_text().replace('0xa000','0x'+v+'000'))
  n='state-'+mode+'-'+v
  run('build-'+n,['aarch64-linux-gnu-gcc',*base,*defs,T/'state.c',H/'guest_context.c',Q/'context.S',T/'state.S',O/'candidate.S',R/'out/night-20261201/indirect-hash/dispatch_gen.o','-Wl,--gc-sections','-o',T/n]);run(n,['qemu-aarch64-static','-cpu','max',T/n])
 for src,name in [('routes.c','routes'),('software-flags.c','software-flags')]:
  deps=[B/'routes-fixture.S'] if name=='routes' else [Q/'context.S',B/'cache-fixture.S'];n=name+'-'+mode
  run('build-'+n,['aarch64-linux-gnu-gcc',*base,*defs,'-Wl,-Ttext-segment=0x50000000',Q/src,H/'guest_context.c',*deps,O/'candidate.S',R/'out/night-20261201/indirect-hash/dispatch_gen.o','-Wl,--gc-sections','-o',T/n])
  for args in ([[],['on']] if name=='routes' else [[]]):run(n+('-DIAG' if args else ''),['qemu-aarch64-static','-cpu','max',T/n,*args])
put(O/'bank-results.json',{'status':'PASS_REAL_PROVIDER_BANKS','tests':results,'source_sha256':sha(O/'candidate.S'),'limits':['Linux TLS fixture; Switch object instructions separate','QEMU not physical Horizon async capture or performance']})
print('REAL_BANKS_COMPLETE',flush=True)
