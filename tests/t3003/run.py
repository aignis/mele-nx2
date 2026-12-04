from pathlib import Path
import subprocess,tarfile,io,json,hashlib,fcntl,resource,argparse,re
from compose import compose
BASE='d756acd9ad3ba0cab0877cafb0dec3c987e0f774'
def main():
 p=argparse.ArgumentParser();p.add_argument('--commit',required=True);p.add_argument('--composition-seed',type=Path);p.add_argument('--tree-seed',type=Path);p.add_argument('--out',type=Path,required=True);a=p.parse_args();resource.setrlimit(resource.RLIMIT_CORE,(0,0))
 g=['git','--git-dir=/mnt/v/masseffect/me1-sw2/.git'];blob=lambda pin,path:subprocess.check_output([*g,'show',pin+':'+path])
 a.commit=subprocess.check_output([*g,'rev-parse',a.commit],text=True).strip()
 out=a.out;out.mkdir(parents=True,exist_ok=False);s=out/'source';s.mkdir();sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
 for pin,paths in [(BASE,['runtime','scripts/t2039','scripts/t1987/cache-fixture.c']),(a.commit,['runtime/cpp','tests/t3003'])]:
  raw=subprocess.check_output([*g,'archive',pin,*paths])
  with tarfile.open(fileobj=io.BytesIO(raw)) as t:t.extractall(s,filter='data')
 generated=Path('/mnt/v/masseffect/me1-sw2/out/t2873/generated')
 for name in ['recomp_context.h']:(s/name).write_bytes((generated/name).read_bytes())
 chunk=(generated/'chunk_002.cpp').read_text();begin=chunk.index('case 0x2ca80ULL:');end=chunk.index('case 0x2cb01ULL:',begin)
 (s/'tree.cpp').write_text('#include "machine.h"\nvoid tree_step(GuestContext*ctx){switch(ctx->rip){\n'+chunk[begin:end]+chunk[chunk.index('case 0x2ca1dULL:'):chunk.index('case 0x2ca30ULL:')]+chunk[chunk.index('case 0x24b0cULL:'):chunk.index('case 0x24b30ULL:')]+'default:fail(ctx->rip);}}\n')
 prior=Path('/mnt/v/masseffect/me1-sw2/out/t2941');proof=json.loads((prior/'receipt.json').read_text())
 raw=(prior/'constructor.cpp').read_bytes();assert hashlib.sha256(raw).hexdigest()==proof['compiled']['constructor.cpp']
 ctor=raw.decode();ctor=ctor[ctor.index('case 0x20ULL:'):ctor.index('default:fail(ctx->rip);')]
 reloc=(prior/'relocations.bin').read_bytes();assert hashlib.sha256(reloc).hexdigest()==proof['artifacts']['relocations.bin']
 (out/'relocations.bin').write_bytes(reloc);(out/'t2941-receipt.json').write_bytes((prior/'receipt.json').read_bytes())
 corrected=Path('/mnt/v/masseffect/me1-sw2/out/t2951');cert=json.loads((corrected/'receipt.json').read_text())
 raw=(corrected/'candidate.cpp').read_bytes();assert hashlib.sha256(raw).hexdigest()==cert['compiled']['candidate.cpp']
 candidate=raw.decode();candidate=candidate[candidate.index('case 0x2c11fULL:'):candidate.index('default:fail(ctx->rip);')]
 second=chunk[chunk.index('case 0x2c0e0ULL:'):chunk.index('case 0x2c11fULL:')]+candidate+chunk[chunk.index('case 0x2c196ULL:'):chunk.index('case 0x2c1a0ULL:')]
 third=(generated/'chunk_181.cpp').read_text()
 ctor+=second+third[third.index('case 0x96c090ULL:'):third.index('case 0x96c150ULL:')]
 helper=(generated/'chunk_341.cpp').read_text()
 asm=(Path('/mnt/v/masseffect/me1-sw2/out/t2354-f41/sources/code_341.s')).read_text()
 following=re.search(r'\.globl _fn_0x([0-9a-f]+)',asm[asm.index('_fn_0x1488830:')+20:])[1]
 ctor+=helper[helper.index('case 0x1488830ULL:'):helper.index('case 0x'+following+'ULL:')]
 virtual=(generated/'chunk_173.cpp').read_text()
 asm_virtual=Path('/mnt/v/masseffect/me1-sw2/out/t2354-f41/sources/code_173.s').read_text()
 next_virtual=re.search(r'\.globl _fn_0x([0-9a-f]+)',asm_virtual[asm_virtual.index('_fn_0x8e7e90:')+20:])[1]
 ctor+=virtual[virtual.index('case 0x8e7e90ULL:'):virtual.index('case 0x'+next_virtual+'ULL:')]
 (out/'t2951-receipt.json').write_bytes((corrected/'receipt.json').read_bytes())
 for name in ['oracle.elf','reference.cpp','bank.cpp']:
  assert sha(corrected/name)==cert['artifacts'][name]
 oracle=subprocess.run([str(corrected/'oracle.elf'),'/mnt/v/masseffect/me1-sw2/out/wt-yield/out/lift/guest_image.bin',str(out/'oracle.bin')],capture_output=True,text=True,check=True)
 (out/'x86.log').write_text(oracle.stdout+oracle.stderr)
 expected_factors={l.split()[1]:l.split()[3:] for l in oracle.stdout.splitlines() if l.startswith('FACTORS ')}
 old=Path('/mnt/v/masseffect/me1-sw2/out/t2935');proof35=json.loads((old/'receipt.json').read_text())
 raw=(old/'startup.cpp').read_bytes();assert hashlib.sha256(raw).hexdigest()==proof35['compiled']['startup.cpp']
 provider=raw.decode();provider=provider[provider.index('case 0x400a71b0ULL:'):provider.index('default:fail(ctx->rip);',provider.index('case 0x400a71b0ULL:'))]
 startup=(generated/'chunk_000.cpp').read_text();startup=startup[startup.index('case 0x80ULL:'):startup.index('case 0xb2ULL:')]
 tree=(s/'tree.cpp').read_text();(s/'tree.cpp').write_text(tree.replace('default:fail(ctx->rip);',ctor+startup+provider+'default:fail(ctx->rip);'))
 (s/'runtime/cpp/guest_provider.h').write_bytes(blob('4737d21285d5fdb3fb984362e83d282ef0bc419b','runtime/cpp/guest_provider.h'))
 root=Path('/mnt/v/masseffect/me1-sw2/out/t2354-f41/sources')
 arm=(root/'code_002.s').read_text();begin=arm.index('    // 0x2ca80:');end=arm.index('    // 0x2cae5:',begin)
 template=(s/'tests/t3003/reference.S').read_text();(s/'tests/t3003/reference.S').write_text(template.replace('// SLICE',' bl _fn_0x1cf49a0\n'+arm[begin:end]))
 synth=(root/'code_462.s').read_text();wrappers='.text\n'
 for pc in ['1cf49a0','1cf4a20','1cf4d80','1cf4a50','1cf4a10']:
  start=synth.index('.globl _fn_0x'+pc);finish=synth.index('.globl',start+7);wrappers+=synth[start:finish]
 (s/'wrappers.S').write_text(wrappers)
 (s/'machine.h').write_bytes(blob('97d32e7d','tests/t2873/machine.h'))
 machine=(s/'machine.h').read_text();machine=machine.replace('template<class T> struct CheckedMemory', 'void trace_guest_write(uint64_t,const void*,size_t);\ntemplate<class T> struct CheckedMemory').replace('memcpy(c->mem_base+address,&value,sizeof value);','trace_guest_write(address,&value,sizeof value);memcpy(c->mem_base+address,&value,sizeof value);');(s/'machine.h').write_text(machine)
 tree=(s/'tree.cpp').read_text().replace('#include "machine.h"','#include "machine.h"\nvoid* traced_memcpy(void*,const void*,size_t);\n#define memcpy traced_memcpy');(s/'tree.cpp').write_text(tree)

 fixture=(s/'scripts/t1987/cache-fixture.c').read_text().split('int main(void){')[0]
 begin=fixture.index('const char *me1_name_for(');end=fixture.index('\n',begin)
 fixture=fixture[:begin]+'const char *me1_name_for(uint64_t s){return s==0x1cf48f0?"scePthreadGetthreadid":NULL;}'+fixture[end:]
 old='void lift_trace_hle(const char *n,uint64_t s,const uint64_t *a,uint64_t r){(void)n;(void)s;(void)a;(void)r;}'
 new='void lift_trace_hle(const char *n,uint64_t s,const uint64_t *a,uint64_t r){uint64_t pc;memcpy(&pc,guest+a[7],8);printf("HLE pc=%llx rdi=%llx rsp=%llx resume=%llx rax=%llx\\n",(unsigned long long)s,(unsigned long long)a[5],(unsigned long long)a[7],(unsigned long long)pc,(unsigned long long)r);}'
 assert old in fixture;fixture=fixture.replace(old,new)
 fixture=fixture.replace('static _Thread_local int slot=-1;', 'static _Thread_local int slot=-1; void set_slot(int n){slot=n;}')
 fixture+='\nunsigned thread_hits;void thread_shim(void){}void _shim_scePthreadGetthreadid(void){}void lift_terminal_indirect(){abort();}\n'
 fixture='\n'.join(l for l in fixture.splitlines() if not l.startswith(('const Me1Import *me1_import_by_entry','const Me1Import me1_import_map[]','const size_t me1_import_map_count=')))+'\n'
 (s/'import_map.c').write_bytes(Path('/mnt/v/masseffect/me1-sw2/out/codex-imports/final/import_map.c').read_bytes())
 (s/'support.c').write_text(fixture)
 shims=(s/'scripts/t2039/sw_libc_shims.c').read_text();(s/'shim.c').write_text(('#include <stdio.h>\n'+shims.replace('if ((operation==LIFT_OP_atexit)) return 0;', 'if ((operation==LIFT_OP_atexit)) {printf("ATEXIT_STUB name=%s operation=%u pointer=%llx registered=0 ignored=1\\n",name,operation,(unsigned long long)a[5]);return 0;}')).replace('cntpct_el0','cntvct_el0'))
 math=(s/'runtime/bare/libm_shims.c').read_text().replace('extern uint8_t guest[];','extern uint8_t *guest;').replace('#include "../switch/source/lift_hle_route.h"','#include "lift_hle_route.h"');(s/'math.c').write_text(math)
 arena=(s/'runtime/switch/source/lift_guest_arena.c').read_text();assert arena.count('    me1_threads_init(LIFT_TLS_OFF);')==1
 (s/'arena.c').write_text(arena.replace('    me1_threads_init(LIFT_TLS_OFF);','    puts("BOUNDARY scheduler initialization deferred; pre-HLE slice only");'))
 (s/'ctx.c').write_bytes(blob('9939926b','scripts/t1931/frozen/home/icasula/e2-t1178-hle-thor/runtime/bare/guest_context.c'))
 seed_compositions=[]
 if a.composition_seed:
  seed=json.loads(a.composition_seed.read_text())
  if a.tree_seed:
   seed_receipt=json.loads((a.tree_seed/'receipt.json').read_text());seed_tree=a.tree_seed/'source/tree.cpp';assert sha(seed_tree)==seed_receipt['inputs']['tree.cpp'];(s/'tree.cpp').write_bytes(seed_tree.read_bytes());seed_compositions=list(seed['compositions'])
  for record in ([] if a.tree_seed else seed['compositions']):
   result=compose(int(record['pc'],16),generated,root,(s/'tree.cpp').read_text());assert result is not None
   text,actual=result;assert actual==record,(actual,record);(s/'tree.cpp').write_text(text);seed_compositions.append(record)
 inputs={str(p.relative_to(s)):sha(p) for p in s.rglob('*') if p.is_file()};commands=[]
 def run(cmd,log):
  commands.append(list(map(str,cmd)));r=subprocess.run(list(map(str,cmd)),capture_output=True,text=True,timeout=240);(out/log).write_text(r.stdout+r.stderr);assert r.returncode==0,(log,r.stderr[-5000:]);return r
 inc=['-I'+str(s),'-I'+str(s/'runtime/cpp'),'-I'+str(s/'runtime/bare'),'-I'+str(s/'runtime/switch/source'),'-I'+str(s/'scripts/t2039'),'-I'+str(s/'runtime/switch/savedata'),'-I/mnt/v/masseffect/me1-sw2/out/codex-imports/final','-I/mnt/v/masseffect/me1-sw2/out/pd3-gen','-I/mnt/v/masseffect/me1-sw2/out/lift-gen']
 flags=['-march=armv8.4-a','-O2','-pthread','-ffunction-sections','-fdata-sections','-fshort-wchar','-DLIFT_SYNC_CHECKS','-DME1_HOST_BENCH','-DME1_SERVICE_TEST','-DLIFT_VIDEOCORE','-DTEST_CANDIDATE']
 files=[s/'import_map.c',s/'support.c',s/'shim.c',s/'math.c',s/'ctx.c',s/'arena.c',s/'wrappers.S',s/'tests/t3003/reference.S',s/'runtime/bare/trampoline.S',s/'runtime/bare/guest_context.S']+[s/'runtime/switch/source'/('lift_'+n+'.c') for n in ['dispatch','sync','heap','heap_core','equeue','videoout']]
 build=Path('/tmp/me1-build/t3003')/out.name;build.mkdir(parents=True,exist_ok=False)
 objs=[]
 for i,f in enumerate(files):
  obj=build/('c'+str(i)+'.o');run(['aarch64-linux-gnu-gcc',*flags,*inc,'-c',f,'-o',obj],'compile-'+str(i)+'.log');objs.append(obj)
 binary=out/'qemu.elf';cxx='/usr/lib/llvm-19/bin/clang++'
 linkcmd=[cxx,'--target=aarch64-linux-gnu','--gcc-toolchain=/usr','-std=c++17','-static','-O2','-nostdinc++','-nostdlib++','-fno-exceptions','-fno-rtti','-fno-strict-aliasing',*inc,s/'runtime/cpp/hle_reentry.cpp',s/'runtime/cpp/import_ingress.cpp',s/'runtime/cpp/atexit_registry.cpp',s/'tree.cpp',s/'tests/t3003/bank.cpp',*objs,'-pthread','-lm','-Wl,--gc-sections,--wrap=host_shim_hit','-Wl,--wrap=pthread_mutex_lock,--wrap=pthread_cond_broadcast,--wrap=pthread_cond_wait','-o',binary]
 run(linkcmd,'link.log')
 compositions=list(seed_compositions);probes=[]
 while True:
  with open('/home/icasula/qemu-bank.lock','a') as lock:
   fcntl.flock(lock,fcntl.LOCK_EX)
   proc=subprocess.run(['qemu-aarch64-static','-cpu','max',str(binary),'entry',str(out/'relocations.bin'),'16777219'],capture_output=True,text=True,timeout=120)
  (out/"last-probe.log").write_text(proc.stdout+proc.stderr)
  assert proc.returncode==3,(proc.returncode,proc.stdout[-3000:],proc.stderr)
  boundary=next(l for l in proc.stdout.splitlines() if l.startswith('T3003_BOUNDARY'))
  probes.append(boundary);print(boundary,flush=True)
  m=re.search(r'reason=missing emitted PC pc=([0-9a-f]+)',boundary)
  if not m:break
  result=compose(int(m[1],16),generated,root,(s/'tree.cpp').read_text())
  if result is None:break
  text,record=result;compositions.append(record);(s/'tree.cpp').write_text(text)
  (out/'composition.json').write_text(json.dumps(dict(compositions=compositions,probes=probes),indent=2))
  run(linkcmd,'link-'+str(len(compositions))+'.log')
 inputs['tree.cpp']=sha(s/'tree.cpp')
 (out/'composition.json').write_text(json.dumps(dict(compositions=compositions,probes=probes),indent=2))
 runs=[]
 with open('/home/icasula/qemu-bank.lock','a') as lock:
  fcntl.flock(lock,fcntl.LOCK_EX)
  for name,expected in [('cpp',0),('f4',0),('tail',0),('entry-16777219',3),('entry-1000000000',3)]:
   cmd=['qemu-aarch64-static','-cpu','max',str(binary),('entry' if name.startswith('entry-') else name)]+([str(out/'relocations.bin'),name.split('-')[1]] if name.startswith('entry-') else [])
   proc=subprocess.run(cmd,capture_output=True,text=True,timeout=60)
   (out/(name+'.log')).write_text(proc.stdout+proc.stderr)
   assert proc.returncode==expected,(name,proc.returncode,proc.stdout,proc.stderr)
   if name.startswith('entry-'):
    line=next(l for l in proc.stdout.splitlines() if l.startswith('FACTORS '));parts=line.split();assert parts[2:]==expected_factors[parts[1]],line
    assert 'T3003_BOUNDARY' in proc.stdout
    assert 'CTOR_RETURN ordinal=3' in proc.stdout
   runs.append(dict(name=name,returncode=proc.returncode))
 logs=[(out/(n+'.log')).read_text() for n in ['cpp','f4']]
 selected=[[l for l in text.splitlines() if l.startswith(('CALL ','STATE '))] for text in logs]
 assert selected[0]==selected[1] and len(selected[0])==7
 for path,h in inputs.items():assert sha(s/path)==h
 receipt=dict(task='T3003',status='CONTINUOUS_CONSTRUCTOR_BATCH',commit=a.commit,base=BASE,composition_seed_sha256=sha(a.composition_seed) if a.composition_seed else None,inputs=inputs,commands=commands,binary_sha256=sha(binary),runs=runs,limitations=['No full boot or Switch validation. Explicit fixture entry at first MutexattrInit, not a capture or continuous boot. F4 comparison ends after Destroy at 0x2cae5. C++ tail uses explicit fixture frames to __cxa_atexit; Continuous ELF entry reuses T2941 emission and relocations with live stack. External guard fixture installed before boot; scheduler deferred. Scheduler deferred; source-object provenance partial.'])
 (out/'receipt.json').write_text(json.dumps(receipt,indent=2)+'\n');print(json.dumps({'status':receipt['status'],'runs':runs}))
if __name__=='__main__':main()



