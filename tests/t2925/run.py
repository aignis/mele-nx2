from pathlib import Path
import subprocess,tarfile,io,json,hashlib,fcntl,resource,argparse,re
BASE='d756acd9ad3ba0cab0877cafb0dec3c987e0f774'
def main():
 p=argparse.ArgumentParser();p.add_argument('--commit',required=True);p.add_argument('--out',type=Path,required=True);a=p.parse_args();resource.setrlimit(resource.RLIMIT_CORE,(0,0))
 g=['git','--git-dir=/mnt/v/masseffect/me1-sw2/.git'];blob=lambda pin,path:subprocess.check_output([*g,'show',pin+':'+path])
 out=a.out;out.mkdir(parents=True,exist_ok=False);s=out/'source';s.mkdir();sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
 for pin,paths in [(BASE,['runtime','scripts/t2039','scripts/t1987/cache-fixture.c']),(a.commit,['runtime/cpp','tests/t2925'])]:
  raw=subprocess.check_output([*g,'archive',pin,*paths])
  with tarfile.open(fileobj=io.BytesIO(raw)) as t:t.extractall(s,filter='data')
 generated=Path('/mnt/v/masseffect/me1-sw2/out/t2873/generated')
 for name in ['recomp_context.h']:(s/name).write_bytes((generated/name).read_bytes())
 chunk=(generated/'chunk_000.cpp').read_text();begin=chunk.index('case 0x80ULL:');end=chunk.index('case 0x99ULL:',begin)
 (s/'tree.cpp').write_text('#include "machine.h"\nvoid tree_step(GuestContext*ctx){switch(ctx->rip){\n'+chunk[begin:end]+'default:fail(ctx->rip);}}\n')
 (s/'machine.h').write_bytes(blob('97d32e7d','tests/t2873/machine.h'))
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
 shims=(s/'scripts/t2039/sw_libc_shims.c').read_text();(s/'shim.c').write_text(('#include <stdio.h>\n'+shims.replace('if ((operation==LIFT_OP_atexit)) return 0;', 'if ((operation==LIFT_OP_atexit)) {printf("ATEXIT_STUB name=%s operation=%u pointer=%llx registered=0 ignored=1\\n",name,operation,(unsigned long long)args[5]);return 0;}')).replace('cntpct_el0','cntvct_el0'))
 math=(s/'runtime/bare/libm_shims.c').read_text().replace('extern uint8_t guest[];','extern uint8_t *guest;').replace('#include "../switch/source/lift_hle_route.h"','#include "lift_hle_route.h"');(s/'math.c').write_text(math)
 root=Path('/mnt/v/masseffect/me1-sw2/out/t2354-f41/sources')
 ref=(root/'code_000.s').read_text();start=ref.index('    // 0x99:');end=ref.index('    // 0xa1:',start)
 synth=(root/'code_463.s').read_text();wb=synth.index('.globl _fn_0x1cf6390');we=synth.index('.globl',wb+7);(s/'wrapper.S').write_text('.text\n'+synth[wb:we])
 template=(s/'tests/t2925/reference.S').read_text();(s/'tests/t2925/reference.S').write_text(template.replace('// SLICE',ref[start:end]))
 arena=(s/'runtime/switch/source/lift_guest_arena.c').read_text();assert arena.count('    me1_threads_init(LIFT_TLS_OFF);')==1
 (s/'arena.c').write_text(arena.replace('    me1_threads_init(LIFT_TLS_OFF);','    puts("BOUNDARY scheduler initialization deferred; pre-HLE slice only");'))
 (s/'ctx.c').write_bytes(blob('9939926b','scripts/t1931/frozen/home/icasula/e2-t1178-hle-thor/runtime/bare/guest_context.c'))
 inputs={str(p.relative_to(s)):sha(p) for p in s.rglob('*') if p.is_file()};commands=[]
 def run(cmd,log):
  commands.append(list(map(str,cmd)));r=subprocess.run(list(map(str,cmd)),capture_output=True,text=True,timeout=240);(out/log).write_text(r.stdout+r.stderr);assert r.returncode==0,(log,r.stderr[-5000:]);return r
 inc=['-I'+str(s),'-I'+str(s/'runtime/cpp'),'-I'+str(s/'runtime/bare'),'-I'+str(s/'runtime/switch/source'),'-I'+str(s/'scripts/t2039'),'-I'+str(s/'runtime/switch/savedata'),'-I/mnt/v/masseffect/me1-sw2/out/codex-imports/final','-I/mnt/v/masseffect/me1-sw2/out/pd3-gen','-I/mnt/v/masseffect/me1-sw2/out/lift-gen']
 flags=['-O2','-pthread','-ffunction-sections','-fdata-sections','-fshort-wchar','-DLIFT_SYNC_CHECKS','-DME1_HOST_BENCH','-DME1_SERVICE_TEST','-DLIFT_VIDEOCORE','-DTEST_CANDIDATE']
 files=[s/'import_map.c',s/'support.c',s/'shim.c',s/'math.c',s/'ctx.c',s/'arena.c',s/'wrapper.S',s/'tests/t2925/reference.S',s/'runtime/bare/trampoline.S',s/'runtime/bare/guest_context.S']+[s/'runtime/switch/source'/('lift_'+n+'.c') for n in ['dispatch','sync','heap','heap_core','equeue','videoout']]
 build=Path('/tmp/me1-build/t2925')/out.name;build.mkdir(parents=True,exist_ok=False)
 objs=[]
 for i,f in enumerate(files):
  obj=build/('c'+str(i)+'.o');run(['aarch64-linux-gnu-gcc',*flags,*inc,'-c',f,'-o',obj],'compile-'+str(i)+'.log');objs.append(obj)
 binary=out/'qemu.elf';cxx='/usr/lib/llvm-19/bin/clang++'
 run([cxx,'--target=aarch64-linux-gnu','--gcc-toolchain=/usr','-std=c++17','-static','-O2','-nostdinc++','-nostdlib++','-fno-exceptions','-fno-rtti','-fno-strict-aliasing',*inc,s/'runtime/cpp/hle_reentry.cpp',s/'runtime/cpp/import_ingress.cpp',s/'tree.cpp',s/'tests/t2925/bank.cpp',s/'tests/t2925/capture.cpp',*objs,'-pthread','-lm','-Wl,--gc-sections,--wrap=host_shim_hit','-Wl,--wrap=pthread_mutex_lock,--wrap=pthread_cond_broadcast,--wrap=pthread_cond_wait','-o',binary],'link.log')
 with open('/home/icasula/qemu-bank.lock','a') as lock:
  fcntl.flock(lock,fcntl.LOCK_EX)
  for name,args in [('f4',['reference'])]:run(['qemu-aarch64-static','-cpu','max',binary,*args],name+'.log')
 log=(out/'f4.log').read_text();result=[l for l in log.splitlines() if l.startswith('STATE ')]
 assert len(result)==1 and 'pc=a1' in result[0] and 'r0=2faffd8' in result[0]
 assert 'CAPTURE writes=0 pages=0' in log and 'ATEXIT_STUB name=atexit' in log and 'pointer=2f00040 registered=0 ignored=1' in log
 neg=subprocess.run(['qemu-aarch64-static','-cpu','max',str(binary),'negative'],capture_output=True,text=True,timeout=60);(out/'negative.log').write_text(neg.stdout+neg.stderr);assert neg.returncode!=0 and 'pc=1cf6380' in neg.stderr
 for path,h in inputs.items():assert sha(s/path)==h
 receipt=dict(task='T2925',status='F4_ATEXIT_SUCCESS_STUB_NO_CALLBACK_REGISTRATION',commit=a.commit,base=BASE,inputs=inputs,commands=commands,binary_sha256=sha(binary),comparison=result,limitations=['Directed continuation of T2921/T2918 fallback capture, not full boot. F4 atexit uses explicit success stub; callback registration and execution are absent. C++ entry from 0x80 still rejects _init_env.', 'Production arena initialization reused; scheduler deferred. Object provenance not globally accredited.'])
 (out/'receipt.json').write_text(json.dumps(receipt,indent=2)+'\n');print(json.dumps({'status':receipt['status'],'comparison':result}))
if __name__=='__main__':main()
