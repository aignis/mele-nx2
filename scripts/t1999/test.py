"""QEMU directed contracts from immutable Git snapshots."""
from pathlib import Path
import subprocess,sys,tarfile,io,fcntl,re
root=Path(sys.argv[1]);tmp=Path('/tmp/me1-build/t1999');out=Path('/mnt/v/masseffect/me1-sw2/out/t1999-terminal-counters');here=root/'scripts/t1999'
base=tmp/'baseline';base.mkdir(exist_ok=True)
a=subprocess.check_output(['git','--git-dir=/mnt/v/masseffect/me1-sw2/.git','archive','0f17de30','runtime'])
with tarfile.open(fileobj=io.BytesIO(a)) as t:t.extractall(base,filter='data')
def run(n,c,expected=0):
 p=subprocess.run(list(map(str,c)),capture_output=True,text=True,timeout=180);(out/(n+'.log')).write_text(p.stdout+p.stderr)
 assert p.returncode==expected,(n,p.returncode,(p.stdout+p.stderr)[-2500:]);print(n,'PASS',flush=True);return p.stdout
common=['-static','-O2','-g','-pthread','-ffunction-sections','-fdata-sections','-fshort-wchar','-DLIFT_SYNC_CHECKS','-DME1_HOST_BENCH','-DME1_SERVICE_TEST','-DLIFT_VIDEOCORE']
frozen=Path('/tmp/me1-build/t1958/final-src');imports=Path('/home/icasula/e2-t1173-hle-indexed')
incs=['-I'+str(p) for p in [root/'runtime/switch/source',root/'runtime/bare',root/'runtime/switch/savedata',frozen/'runtime/switch/source',frozen/'runtime/bare',imports/'out/codex-imports/final',imports/'out/pd3-gen',imports/'out/lift-gen']]
for mode,source in [('base',base),('normal',root),('diag',root)]:
 fixture=(root/'scripts/t1987/cache-fixture.c').read_text()
 if mode!='base':
  fixture=fixture.replace('void lift_terminal_hle_enter(){} void lift_terminal_hle_leave(){}', 'static _Thread_local unsigned terminal_enters,terminal_leaves;\nvoid lift_terminal_hle_enter(){terminal_enters++;} void lift_terminal_hle_leave(){terminal_leaves++;}')
  fixture=fixture.replace('static void *worker(void*arg){', '''extern _Thread_local unsigned lift_hle_calls;
extern _Thread_local const char *lift_last_shim;
extern _Thread_local uint64_t lift_last_site;
extern unsigned lift_hle_limit;
static void *limited(void *a){call(0x11010,0x1000,0,0,0,0);return 0;}
static void *worker(void*arg){assert(!lift_hle_calls&&!lift_last_shim&&!lift_last_site&&!terminal_enters&&!terminal_leaves);''')
  fixture=fixture.replace('digests[slot]=digest;return 0;', '''assert(call(0x11010,0x1000,0,0,0,0)==5);
#ifdef LIFT_CALL_DIAGNOSTICS
 assert(lift_hle_calls==1&&lift_last_site==0x11010&&lift_last_shim&&terminal_enters==1&&terminal_leaves==1);
#else
 assert(!lift_hle_calls&&!lift_last_site&&!lift_last_shim&&!terminal_enters&&!terminal_leaves);
#endif
 digests[slot]=digest;return 0;''')
  fixture=fixture.replace('int main(void){','int main(int argc,char**argv){')
  fixture=fixture.replace('pthread_t t[8];', '''if(argc>1){lift_hle_limit=1;pthread_t t;assert(!pthread_create(&t,0,limited,0));pthread_join(t,0);puts("FIRST_LIMIT_CALL_RETURNED");fflush(stdout);assert(!pthread_create(&t,0,limited,0));pthread_join(t,0);abort();}
 pthread_t t[8];''')
 f=tmp/(mode+'-fixture.c');f.write_text(fixture)
 shim=(source/'runtime/switch/source/sw_libc_shims125.c').read_text().replace('cntpct_el0','cntvct_el0').replace('return nro_sh_call(op, block);','return host_sh_call(op, block);')
 sh=tmp/(mode+'-shim.c');sh.write_text('extern long host_sh_call(unsigned long,unsigned long*);\n'+shim)
 files=[source/'runtime/switch/source/lift_sync.c',source/'runtime/bare/libm_shims.c',sh,f]+[source/'runtime/switch/source'/('lift_'+n+'.c') for n in ['dispatch','heap','heap_core','equeue','videoout']]
 exe=tmp/mode
 run('build-'+mode,['aarch64-linux-gnu-gcc',*common,*incs,'-DTEST_CANDIDATE',*(['-DLIFT_CALL_DIAGNOSTICS'] if mode=='diag' else []),*files,'-lm','-Wl,--gc-sections','-Wl,--wrap=pthread_mutex_lock,--wrap=pthread_cond_broadcast,--wrap=pthread_cond_wait','-o',exe])
 with open('/tmp/me1-build/qemu-bank.lock','a') as lock:
  fcntl.flock(lock,fcntl.LOCK_EX);run('qemu-'+mode,['qemu-aarch64-static',exe])
  if mode!='base':
   log=run('limit-'+mode,['qemu-aarch64-static',exe,'--limit'],41);assert 'FIRST_LIMIT_CALL_RETURNED' in log and 'calls=2' in log
for mode in ['normal','diag']:
 exe=tmp/('fast-'+mode)
 run('build-fast-'+mode,['aarch64-linux-gnu-gcc',*common,*incs,*(['-DLIFT_CALL_DIAGNOSTICS'] if mode=='diag' else []),here/'fast.c',root/'runtime/host/vc_dispatch_trampoline.S',root/'runtime/switch/source/sw_trampoline.S','-o',exe])
 with open('/tmp/me1-build/qemu-bank.lock','a') as lock:
  fcntl.flock(lock,fcntl.LOCK_EX);run('qemu-fast-'+mode,['qemu-aarch64-static',exe])
d=[re.search(r'DIGESTS.*',(out/('qemu-'+m+'.log')).read_text())[0] for m in ['base','normal','diag']];assert len(set(d))==1
print('PASS slow paired digests, diagnostics OFF/ON, global opt-in limit across native threads, fast ASM, native TLS lifecycle')
