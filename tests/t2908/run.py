from pathlib import Path
import subprocess,tarfile,io,json,hashlib,fcntl,resource,argparse,re
BASE='d756acd9ad3ba0cab0877cafb0dec3c987e0f774'
def main():
 p=argparse.ArgumentParser();p.add_argument('--commit',required=True);p.add_argument('--out',type=Path,required=True);a=p.parse_args();resource.setrlimit(resource.RLIMIT_CORE,(0,0))
 g=['git','--git-dir=/mnt/v/masseffect/me1-sw2/.git'];blob=lambda pin,path:subprocess.check_output([*g,'show',pin+':'+path])
 out=a.out;out.mkdir(parents=True,exist_ok=False);s=out/'source';s.mkdir();sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
 for pin,paths in [(BASE,['runtime','scripts/t2039','scripts/t1987/cache-fixture.c']),(a.commit,['runtime/cpp','tests/t2908'])]:
  raw=subprocess.check_output([*g,'archive',pin,*paths])
  with tarfile.open(fileobj=io.BytesIO(raw)) as t:t.extractall(s,filter='data')
 generated=Path('/mnt/v/masseffect/me1-sw2/out/t2873/generated')
 for name in ['recomp_context.h']:(s/name).write_bytes((generated/name).read_bytes())
 chunk=(generated/'chunk_038.cpp').read_text();begin=chunk.index('case 0x2042bfULL:');end=chunk.index('case 0x2042d2ULL:',begin)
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
 shims=(s/'scripts/t2039/sw_libc_shims.c').read_text()
 # Keep the complete real body and route selection. Instrument only helper entry.
 marker='return (uint64_t)(0x100 + me1_current_slot());';assert shims.count(marker)==1
 shims=shims.replace(marker,'extern unsigned thread_hits;++thread_hits;printf("THREAD slot=%d\\n",me1_current_slot());'+marker)
 shims='extern long host_sh_call(unsigned long,unsigned long*);\n'+shims.replace('cntpct_el0','cntvct_el0').replace('return nro_sh_call(op, block);','return host_sh_call(op, block);')
 (s/'shim.c').write_text(shims)
 math=(s/'runtime/bare/libm_shims.c').read_text().replace('extern uint8_t guest[];','extern uint8_t *guest;').replace('#include "../switch/source/lift_hle_route.h"','#include "lift_hle_route.h"');(s/'math.c').write_text(math)
 root=Path('/mnt/v/masseffect/me1-sw2/out/t2354-f41/sources')
 synth=(root/'code_462.s').read_text();start=synth.index('.globl _fn_0x1cf48f0');end=synth.index('.globl',start+7)
 (s/'wrapper.S').write_text('.text\n'+synth[start:end])
 ref=(root/'code_038.s').read_text();start=ref.index('    // 0x2042bf:');end=ref.index('    // 0x2042d2:',start)
 template=(s/'tests/t2908/reference.S').read_text();(s/'tests/t2908/reference.S').write_text(template.replace('// SLICE',ref[start:end]))
 (s/'ctx.c').write_bytes(blob('9939926b','scripts/t1931/frozen/home/icasula/e2-t1178-hle-thor/runtime/bare/guest_context.c'))
 inputs={str(p.relative_to(s)):sha(p) for p in s.rglob('*') if p.is_file()};commands=[]
 def run(cmd,log):
  commands.append(list(map(str,cmd)));r=subprocess.run(list(map(str,cmd)),capture_output=True,text=True,timeout=240);(out/log).write_text(r.stdout+r.stderr);assert r.returncode==0,(log,r.stderr[-5000:]);return r
 inc=['-I'+str(s),'-I'+str(s/'runtime/cpp'),'-I'+str(s/'runtime/bare'),'-I'+str(s/'runtime/switch/source'),'-I'+str(s/'scripts/t2039'),'-I'+str(s/'runtime/switch/savedata'),'-I/mnt/v/masseffect/me1-sw2/out/codex-imports/final','-I/mnt/v/masseffect/me1-sw2/out/pd3-gen','-I/mnt/v/masseffect/me1-sw2/out/lift-gen']
 flags=['-O2','-pthread','-ffunction-sections','-fdata-sections','-fshort-wchar','-DLIFT_SYNC_CHECKS','-DME1_HOST_BENCH','-DME1_SERVICE_TEST','-DLIFT_VIDEOCORE','-DTEST_CANDIDATE']
 files=[s/'import_map.c',s/'support.c',s/'shim.c',s/'math.c',s/'ctx.c',s/'wrapper.S',s/'tests/t2908/reference.S',s/'runtime/bare/trampoline.S',s/'runtime/bare/guest_context.S']+[s/'runtime/switch/source'/('lift_'+n+'.c') for n in ['dispatch','sync','heap','heap_core','equeue','videoout']]
 build=Path('/tmp/me1-build/t2908')/out.name;build.mkdir(parents=True,exist_ok=False)
 objs=[]
 for i,f in enumerate(files):
  obj=build/('c'+str(i)+'.o');run(['aarch64-linux-gnu-gcc',*flags,*inc,'-c',f,'-o',obj],'compile-'+str(i)+'.log');objs.append(obj)
 binary=out/'qemu.elf';cxx='/usr/lib/llvm-19/bin/clang++'
 run([cxx,'--target=aarch64-linux-gnu','--gcc-toolchain=/usr','-std=c++17','-static','-O2','-nostdinc++','-nostdlib++','-fno-exceptions','-fno-rtti','-fno-strict-aliasing',*inc,s/'runtime/cpp/hle_reentry.cpp',s/'runtime/cpp/import_ingress.cpp',s/'tree.cpp',s/'tests/t2908/bank.cpp',*objs,'-pthread','-lm','-Wl,--gc-sections','-Wl,--wrap=pthread_mutex_lock,--wrap=pthread_cond_broadcast,--wrap=pthread_cond_wait','-o',binary],'link.log')
 with open('/home/icasula/qemu-bank.lock','a') as lock:
  fcntl.flock(lock,fcntl.LOCK_EX)
  for name,args in [('cpp',[]),('f4',['reference'])]:run(['qemu-aarch64-static','-cpu','max',binary,*args],name+'.log')
 logs={n:(out/(n+'.log')).read_text() for n in ['cpp','f4']}
 for log in logs.values():
  assert log.count('THREAD slot=-1')==1 and log.count('THREAD slot=21')==1
  assert 'rsp=7fff8 resume=2042c4 rax=ff' in log and 'rsp=7fff8 resume=2042c4 rax=115' in log
 result=[[l for l in logs[n].splitlines() if l.startswith('RESULT ')] for n in ['cpp','f4']];assert result[0]==result[1] and len(result[0])==2
 for path,h in inputs.items():assert sha(s/path)==h
 receipt=dict(task='T2908',status='PASS_REAL_THREADID_IMPORT',commit=a.commit,base=BASE,inputs=inputs,commands=commands,binary_sha256=sha(binary),comparison=result,handler_hits_per_run=1,limitations=['Directed emitted six-instruction slice, not complete function or boot.','Platform boundaries T1987; source transformations recorded by recipe.','Object provenance not globally accredited.'])
 (out/'receipt.json').write_text(json.dumps(receipt,indent=2)+'\n');print(json.dumps({'status':receipt['status'],'comparison':result}))
if __name__=='__main__':main()
