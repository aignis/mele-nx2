"""Incremental sealed lookup reproduction and real generated-provider banks (WSL)."""
import hashlib,json,re,subprocess,sys,shutil,resource,os
from pathlib import Path
resource.setrlimit(resource.RLIMIT_CORE,(0,0))
here=Path(__file__).resolve().parent
repo=here.parents[1]
os.environ['GIT_DIR']='/mnt/v/masseffect/me1-sw2/.git/worktrees/wt-e1-native-compose'
os.environ['GIT_WORK_TREE']=str(repo)
out=Path('/mnt/v/masseffect/me1-sw2/out/night-20261201/indirect-counter')
tmp=Path('/tmp/me1-build/t1761'); tmp.mkdir(parents=True,exist_ok=True)
base=Path('/home/icasula/e2-t72-all-in-one/runtime/switch/build-72-all-in-one-ME1')
historical=Path('/home/icasula/e1-t793-indirect-fastpath')
cc='/opt/devkitpro/devkitA64/bin/aarch64-none-elf-gcc'
flags=['-g','-Wall','-Wextra','-O2','-ffunction-sections','-mcpu=cortex-a78c+crypto','-mtp=soft','-fPIE','-D__SWITCH__']
results=[]
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def run(name,cmd,expected=0,cwd=None):
 p=subprocess.run(list(map(str,cmd)),cwd=cwd,capture_output=True,text=True,timeout=240)
 (out/(name+'.log')).write_text(p.stdout+p.stderr)
 assert p.returncode==expected,(name,p.returncode,p.stderr[-1500:])
 results.append(dict(name=name,returncode=p.returncode,command=list(map(str,cmd))))
 return p
source=base/'dispatch_gen_patched.c'
run('reproduce',[cc,*flags,'-c',source,'-o',tmp/'baseline.o'],cwd=base)
assert sha(tmp/'baseline.o')==sha(base/'dispatch_gen.o')=='c5a5820fd488a85d2e0aaa5819c6c3d60953efc0a4de3bdd0eec2f5d0d079f91'
shutil.copy2(source,out/'baseline.c')
run('patch',[sys.executable,here/'patch.py',out/'baseline.c',out/'dispatch_gen_patched.c'])
commit=subprocess.check_output(['git','-C',str(repo),'rev-parse','HEAD'],text=True).strip()
spec={'name':'sealed133-counter-1a','script':{'local_path':str(here/'patch.py'),'git_path':'scripts/t1761/patch.py'},'inputs':[{'local_path':str(out/'baseline.c')}],'outputs':[str(out/'dispatch_gen_patched.c')],'command':[sys.executable,str(here/'patch.py'),str(out/'baseline.c'),str(out/'dispatch_gen_patched.c')]}
(out/'transform.json').write_text(json.dumps(spec,indent=2))
run('compile',[sys.executable,repo/'scripts/compile_with_receipt.py','--object',out/'dispatch_gen.o','--output-receipt',out/'compile-receipt.json','--source-repo',repo,'--source-commit',commit,'--generated-source',out/'dispatch_gen_patched.c','--transform-spec',out/'transform.json','--',cc,*flags,'-c',out/'dispatch_gen_patched.c','-o',out/'dispatch_gen.o'])
s=source.read_text(); keys=re.findall(r'\{ 0x([0-9a-f]+)ull,',s)
assert len(keys)==75320
stubs='\n.text\n'+''.join(f'.global _fn_0x{k}\n_fn_0x{k}: ret\n' for k in keys)
(tmp/'stubs.S').write_text(stubs)
for mode,compiler,extra in [('qemu','aarch64-linux-gnu-gcc',['-static']),('ubsan','gcc',['-fsanitize=undefined','-fno-sanitize-recover=all']),('asan','gcc',['-fsanitize=address','-fno-omit-frame-pointer'])]:
 # x86 stubs have the same RET spelling; keep a distinct address for every row.
 exe=tmp/('counter-'+mode)
 run('build-'+mode,[compiler,'-O2','-pthread',*extra,out/('dispatch_gen.o' if mode=='qemu' else 'dispatch_gen_patched.c'),here/'counter.c',tmp/'stubs.S','-o',exe])
 run('counter-'+mode,(['qemu-aarch64-static','-cpu','max'] if mode=='qemu' else [])+[exe])
# OFF negative: original always-incrementing provider must fail explicit freeze oracle.
run('build-negative',['aarch64-linux-gnu-gcc','-static','-O2','-pthread',out/'baseline.c',here/'counter.c',tmp/'stubs.S','-o',tmp/'negative'])
p=run('negative',['qemu-aarch64-static','-cpu','max',tmp/'negative'],-6)
assert 'Assertion' in p.stderr
# Retain original cache/register/quota oracles, adapting ONLY diagnostic expectations.
c=(historical/'out/t793/counters-exact/cache.c').read_text()
first=int(keys[0],16); bucket=lambda x:(x^(x>>12))&4095
second=next(int(k,16) for k in keys[1:] if bucket(int(k,16))==bucket(first))
k1,k2=f'{first:x}',f'{second:x}'
c=c.replace('_fn_0x1000100','_fn_0x'+k2).replace('_fn_0x100','_fn_0x'+k1)
c=c.replace('0x1000100','0x'+k2).replace('0x100','0x'+k1)
c=c.replace('uint64_t me1_diag_block','uint64_t lift_diag_block')
c=c.replace('void recomp_note_target(uint64_t rip,unsigned long n){(void)rip;(void)n;}',f'void recomp_note_target(uint64_t rip,unsigned long n){{assert(n==65536);cache_jump(0x{k1});(void)rip;}}')
for n in range(1,8):c=c.replace(f'lookups=={n}',f'lookups=={0 if n<5 else 1}')
c=c.replace(' puts("INDIRECT_CACHE_CONTRACT_PASS")',f' recomp_lookup_calls=65535;recomp_sample_enabled=1;cache_call(0x{k1});assert(recomp_lookup_calls==65537 && diag_calls==9);\n puts("INDIRECT_CACHE_CONTRACT_PASS")')
(out/'cache-adapted.c').write_text(c)
fixture=(historical/'tests/arm64/indirect/cache_fixture.S').read_text()
fixture+='\n.text\n'+''.join(f'.global _fn_0x{k}\n'+(f'.set _fn_0x{k},cache_target\n' if int(k,16)==first else f'.set _fn_0x{k},cache_target_alt\n' if int(k,16)==second else f'_fn_0x{k}: ret\n') for k in keys)
(tmp/'cache-fixture.S').write_text(fixture)
shutil.copy2(base/'bare_dispatch_guest.S',out/'bare_dispatch_guest.S')
shutil.copy2(base.parent.parent/'bare/guest_context_asm.h',out/'guest_context_asm.h')
run('build-cache',['aarch64-linux-gnu-gcc','-static','-no-pie','-O2','-DLIFT_INDIRECT_CACHE','-I'+str(out),out/'cache-adapted.c',tmp/'cache-fixture.S',out/'bare_dispatch_guest.S',out/'dispatch_gen.o','-o',tmp/'cache'])
run('cache-register-quota',['qemu-aarch64-static','-cpu','max',tmp/'cache'])
routes=(historical/'tests/arm64/indirect/acceptance/routes.c').read_text()
routes=routes.replace('unsigned lift_fast_diag_block,recomp_sample_enabled;','unsigned lift_fast_diag_block;extern int recomp_sample_enabled; extern unsigned long recomp_lookup_calls;')
start=routes.index('void *recomp_lookup_guest(');end=routes.index('static void *worker',start)
routes=routes[:start]+'void recomp_note_target(uint64_t rip,unsigned long n){(void)rip;(void)n;}\n'+routes[end:]
routes=routes.replace('me1_diag_block','lift_diag_block').replace('0x1000100','0x'+k2).replace('0x100','0x'+k1)
routes=routes.replace(' pthread_t threads[4];',' recomp_sample_enabled=argc>1;\n pthread_t threads[4];').replace('int main(void)','int main(int argc,char **argv)').replace(' /* Miss',' (void)argv;\n /* Miss')
routes=routes.replace(' printf(', ' assert(recomp_lookup_calls==(argc>1?160000:0));\n printf(')
routes=routes.replace('lookups=%u','lookups=%lu').replace('atomic_load(&lookups)','recomp_lookup_calls')
(out/'routes-adapted.c').write_text(routes)
rf=(historical/'tests/arm64/indirect/acceptance/routes.S').read_text()
rf+='\n.text\n.global _recomp_guest_context_v2\n_recomp_guest_context_v2:\n mrs x16,tpidr_el0\n add x16,x16,#:tprel_hi12:lift_host_main_context_v2\n add x16,x16,#:tprel_lo12_nc:lift_host_main_context_v2\n ret\n'
rf+='\n.text\n'+''.join(f'.global _fn_0x{k}\n'+(f'.set _fn_0x{k},target_a\n' if int(k,16)==first else f'.set _fn_0x{k},target_b\n' if int(k,16)==second else f'_fn_0x{k}: ret\n') for k in keys)
(tmp/'routes-fixture.S').write_text(rf)
run('build-routes',['aarch64-linux-gnu-gcc','-static','-no-pie','-Wl,-Ttext-segment=0x50000000','-O2','-pthread','-DLIFT_INDIRECT_CACHE','-I'+str(out),out/'routes-adapted.c',tmp/'routes-fixture.S',out/'bare_dispatch_guest.S',out/'dispatch_gen.o','-o',tmp/'routes'])
for i in range(5):
 for mode in ('OFF','ON'):
  run(f'routes-stress-{mode}-{i}',['qemu-aarch64-static','-cpu','max',tmp/'routes']+(['on'] if mode=='ON' else []))
report={'task':'T1761','status':'BANKS_PASS','commit':commit,'baseline_exact':True,'tests':results,'changed_object':'dispatch_gen.o','hashes':{p.name:sha(p) for p in out.iterdir() if p.is_file() and p.name not in ('results.json','compose-recipe.json')},'limits':['No physical benefit measured','QEMU does not certify weak hardware ordering','Historical generated baseline preserved by hash; original generator input Git provenance incomplete','Reentry tested in actual lookup callback; complete HLE bridge reentry pending']}
(out/'results.json').write_text(json.dumps(report,indent=2)+'\n')
print('T1761 BANKS_PASS',flush=True)
