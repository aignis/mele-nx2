from pathlib import Path
import subprocess,tarfile,io,json,hashlib,fcntl,resource,argparse,re
BASE='d756acd9ad3ba0cab0877cafb0dec3c987e0f774'
def main():
 p=argparse.ArgumentParser();p.add_argument('--commit',required=True);p.add_argument('--out',type=Path,required=True);a=p.parse_args();resource.setrlimit(resource.RLIMIT_CORE,(0,0))
 g=['git','--git-dir=/mnt/v/masseffect/me1-sw2/.git'];blob=lambda pin,path:subprocess.check_output([*g,'show',pin+':'+path])
 out=a.out;out.mkdir(parents=True,exist_ok=False);s=out/'source';s.mkdir();sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
 for pin,paths in [(BASE,['runtime','scripts/t2039','scripts/t1987/cache-fixture.c']),(a.commit,['runtime/cpp','tests/t2900'])]:
  raw=subprocess.check_output([*g,'archive',pin,*paths])
  with tarfile.open(fileobj=io.BytesIO(raw)) as t:t.extractall(s,filter='data')
 generated=Path('/mnt/v/masseffect/me1-sw2/out/t2873/generated')
 for name in ['tree.cpp','recomp_context.h']:(s/name).write_bytes((generated/name).read_bytes())
 assert sha(s/'tree.cpp')=='4c9f86b6a711db7d6e766cc71cc0c4fb7d257d1607192d265ede4982b9c89df9'
 (s/'machine.h').write_bytes(blob('97d32e7d','tests/t2873/machine.h'))
 fixture=(s/'scripts/t1987/cache-fixture.c').read_text().split('int main(void){')[0]
 begin=fixture.index('const char *me1_name_for(');end=fixture.index('\n',begin)
 fixture=fixture[:begin]+'const char *me1_name_for(uint64_t s){return s==0x2782100?"sceKernelSleep":NULL;}'+fixture[end:]
 old='void lift_trace_hle(const char *n,uint64_t s,const uint64_t *a,uint64_t r){(void)n;(void)s;(void)a;(void)r;}'
 new='void lift_trace_hle(const char *n,uint64_t s,const uint64_t *a,uint64_t r){uint64_t pc;memcpy(&pc,guest+a[7],8);printf("HLE pc=%llx rdi=%llx rsp=%llx resume=%llx rax=%llx\\n",(unsigned long long)s,(unsigned long long)a[5],(unsigned long long)a[7],(unsigned long long)pc,(unsigned long long)r);}'
 assert old in fixture;fixture=fixture.replace(old,new)
 fixture+='\nunsigned sleep_hits;void sleep_shim(void){}void _shim_sceKernelSleep(void){}void lift_terminal_indirect(){abort();}\n'
 (s/'support.c').write_text(fixture)
 shims=(s/'scripts/t2039/sw_libc_shims.c').read_text()
 # Keep the complete real body and route selection. Instrument only helper entry.
 marker='static void me1_sleep_ns(uint64_t ns) {';assert shims.count(marker)==1
 shims=shims.replace(marker,marker+'\n extern unsigned sleep_hits;++sleep_hits;printf("SLEEP ns=%llu\\n",(unsigned long long)ns);')
 shims='extern long host_sh_call(unsigned long,unsigned long*);\n'+shims.replace('cntpct_el0','cntvct_el0').replace('return nro_sh_call(op, block);','return host_sh_call(op, block);')
 (s/'shim.c').write_text(shims)
 math=(s/'runtime/bare/libm_shims.c').read_text().replace('extern uint8_t guest[];','extern uint8_t *guest;').replace('#include "../switch/source/lift_hle_route.h"','#include "lift_hle_route.h"');(s/'math.c').write_text(math)
 synth=Path('/mnt/v/masseffect/me1-sw2/out/t2354-f41/sources/guest_modules_synth.s').read_text();start=synth.index('.globl _fn_0x2782100');end=synth.index('.globl',start+7)
 wrapper=synth[start:end];assert '_shim_sceKernelSleep' in wrapper;(s/'wrapper.S').write_text('.text\n'+wrapper)
 (s/'ctx.c').write_bytes(blob('9939926b','scripts/t1931/frozen/home/icasula/e2-t1178-hle-thor/runtime/bare/guest_context.c'))
 inputs={str(p.relative_to(s)):sha(p) for p in s.rglob('*') if p.is_file()};commands=[]
 def run(cmd,log):
  commands.append(list(map(str,cmd)));r=subprocess.run(list(map(str,cmd)),capture_output=True,text=True,timeout=240);(out/log).write_text(r.stdout+r.stderr);assert r.returncode==0,(log,r.stderr[-5000:]);return r
 inc=['-I'+str(s),'-I'+str(s/'runtime/cpp'),'-I'+str(s/'runtime/bare'),'-I'+str(s/'runtime/switch/source'),'-I'+str(s/'scripts/t2039'),'-I'+str(s/'runtime/switch/savedata'),'-I/mnt/v/masseffect/me1-sw2/out/codex-imports/final','-I/mnt/v/masseffect/me1-sw2/out/pd3-gen','-I/mnt/v/masseffect/me1-sw2/out/lift-gen']
 flags=['-O2','-pthread','-ffunction-sections','-fdata-sections','-fshort-wchar','-DLIFT_SYNC_CHECKS','-DME1_HOST_BENCH','-DME1_SERVICE_TEST','-DLIFT_VIDEOCORE','-DTEST_CANDIDATE']
 files=[s/'support.c',s/'shim.c',s/'math.c',s/'ctx.c',s/'wrapper.S',s/'tests/t2900/reference.S',s/'runtime/bare/trampoline.S',s/'runtime/bare/guest_context.S']+[s/'runtime/switch/source'/('lift_'+n+'.c') for n in ['dispatch','sync','heap','heap_core','equeue','videoout']]
 build=Path('/tmp/me1-build/t2900')/out.name;build.mkdir(parents=True,exist_ok=False)
 objs=[]
 for i,f in enumerate(files):
  obj=build/('c'+str(i)+'.o');run(['aarch64-linux-gnu-gcc',*flags,*inc,'-c',f,'-o',obj],'compile-'+str(i)+'.log');objs.append(obj)
 binary=out/'qemu.elf';cxx='/usr/lib/llvm-19/bin/clang++'
 run([cxx,'--target=aarch64-linux-gnu','--gcc-toolchain=/usr','-std=c++17','-static','-O2','-nostdinc++','-nostdlib++','-fno-exceptions','-fno-rtti','-fno-strict-aliasing',*inc,s/'runtime/cpp/hle_reentry.cpp',s/'runtime/cpp/import_ingress.cpp',s/'tree.cpp',s/'tests/t2900/bank.cpp',*objs,'-pthread','-lm','-Wl,--gc-sections','-Wl,--wrap=pthread_mutex_lock,--wrap=pthread_cond_broadcast,--wrap=pthread_cond_wait','-o',binary],'link.log')
 with open('/home/icasula/qemu-bank.lock','a') as lock:
  fcntl.flock(lock,fcntl.LOCK_EX)
  for name,args in [('cpp',[]),('f4',['reference'])]:run(['qemu-aarch64-static','-cpu','max',binary,*args],name+'.log')
 logs={n:(out/(n+'.log')).read_text() for n in ['cpp','f4']}
 for log in logs.values():assert log.count('SLEEP ns=0')==1
 pattern=r'HLE pc=2782100 rdi=0 rsp=7fff8 resume=1753e30 rax=0'
 assert all(re.search(pattern,log) for log in logs.values())
 result=[next(l for l in logs[n].splitlines() if l.startswith('RESULT ')) for n in ['cpp','f4']];assert result[0]==result[1]
 for path,h in inputs.items():assert sha(s/path)==h
 receipt=dict(task='T2900',status='PASS_REAL_SLEEP_IMPORT',commit=a.commit,base=BASE,inputs=inputs,commands=commands,binary_sha256=sha(binary),comparison=result,handler_hits_per_run=1,limitations=['Directed emitted CALL/TEST slice 0x1753e2d -> 0x1753e30 -> 0x1753e32, not full game.','T1987 platform boundaries; complete existing host dispatcher, HLE body, route, sync and provider sources retained.','Instrumentation adds a counter/print at existing me1_sleep_ns entry; neither handler nor return is synthesized.','F4 reference uses BASE production trampoline and original synthetic wrapper.'])
 (out/'receipt.json').write_text(json.dumps(receipt,indent=2)+'\n');print(json.dumps({'status':receipt['status'],'comparison':result}))
if __name__=='__main__':main()
