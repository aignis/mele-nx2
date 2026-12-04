"""Compile isolated bridges with receipts and run differential full-state QEMU banks."""
from pathlib import Path
import subprocess,sys,json,hashlib,shutil,os
from transform import transform
W=Path(__file__).resolve().parents[2];R=Path('/mnt/v/masseffect/me1-sw2');O=R/'out/t2825';B=Path('/tmp/me1-build/t2825');B.mkdir(parents=True,exist_ok=True)
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
closure=json.loads((O/'closure.json').read_text());assert closure['status']=='PASS'
for mode in ['thor','switch']:assert sha(closure[mode]['path'])==closure[mode]['sha256']
C=sys.argv[1];G=['git','--git-dir='+str(R/'.git')]
base=R/'out/t2806/baseline-sw_trampoline.S'
assert sha(base)==json.loads((R/'out/t2819/build.json').read_text())['original_bridge_sha256']
(O/'bridge.S').write_text(transform(base.read_text()))
incs=['-I'+str(W/'runtime/bare'),'-I'+str(W/'runtime/switch/source')]
def run(cmd,log):
 p=subprocess.run(list(map(str,cmd)),capture_output=True,text=True,timeout=90);(O/log).write_text(p.stdout+p.stderr);assert p.returncode==0,(log,p.stdout[-1500:],p.stderr[-1500:]);return p.stdout
for n in ['bank.c','registers.S']:(B/n).write_bytes(subprocess.check_output([*G,'show','e1/t2806-nzcv-spill:scripts/t2806/'+n]))
text=(B/'bank.c').read_text()
text=text.replace('static uint64_t fast(', 'uint64_t fast(')
text=text.replace('void host_shim_hit(uint64_t shim', 'extern uint64_t lift_fast_threadid(uint8_t*,uint64_t,uint64_t,uint64_t) __attribute__((alias("fast")));\nvoid host_shim_hit(uint64_t shim')
# Eight simultaneous TLS identities exercise the selected exclusive path and all flags.
text=text.replace('static void *worker(void*a){expected_site=0x1000;', 'static void *worker(void*a){expected_site=0x1000;')
text=text.replace('int main(int argc,char**argv){','int directed_main(int argc,char**argv){')
text += r'''
static void *pilot_worker(void *arg){
 expected_site=0x1000;fp_return=0;nest=0;rebind=0;
 for(unsigned slot=0;slot<4;slot++)for(unsigned n=0;n<16;n++){
  fast_value=0x100+(uintptr_t)arg*4+slot;flags=(uint64_t)n<<28;
  setfp((uint64_t)(slot&3)<<22,1);assert(invoke()==fast_value);
  assert(readcr()==((uint64_t)(slot&3)<<22)&&readsr()==1);
 }
 return 0;
}
int main(int argc,char**argv){
 directed_main(argc,argv);external_entry=0;lift_fast_tbl[0]=(uintptr_t)fast|1;
 expected_site=0x1000;fp_return=0;rebind=1;nest=1;fast_value=UINT64_MAX;
 for(unsigned n=0;n<16;n++)once(n,n&3);
 nest=0;pthread_t ts[8];for(uintptr_t t=0;t<8;t++)assert(!pthread_create(&ts[t],0,pilot_worker,(void*)t));
 for(unsigned t=0;t<8;t++)pthread_join(ts[t],0);
 puts("PASS exclusive identity tagged fallback/reentry; 8 threads x4 slots x16 NZCV; FPCR/FPSR full SIMD/GPR canaries");return 0;
}
'''
(B/'bank.c').write_text(text)
tests={}
for mode,defs in [('original',[]),('pilot',['-DT2825_CERTIFIED']),('diag',['-DT2825_CERTIFIED','-DLIFT_CALL_DIAGNOSTICS'])]:
 cmd=['aarch64-linux-gnu-gcc','-static','-O2','-g','-pthread',*incs,*defs,B/'bank.c',B/'registers.S',O/'bridge.S',W/'runtime/bare/guest_context.S','-o',B/mode]
 run(cmd,mode+'-build.log')
 for extra in [False,True]:
  key=mode+('-extra' if extra else '');tests[key]=run(['qemu-aarch64-static',B/mode]+(['--extra'] if extra else []),key+'-qemu.log');print('QEMU_PASS',key,flush=True)
sys.path.insert(0,str(W/'scripts/t1987'));from compile_with_receipt import compile_with_receipt
os.environ.update(GIT_DIR=str(R/'.git/worktrees/wt-e1-plan-runtime'),GIT_COMMON_DIR=str(R/'.git'),GIT_WORK_TREE=str(W))
for mode,cc in [('native','aarch64-linux-gnu-gcc'),('switch','/opt/devkitpro/devkitA64/bin/aarch64-none-elf-gcc')]:
 for active in [False,True]:
  name=mode+('-pilot' if active else '-original');obj=B/(name+'.o');dep=B/(name+'.d')
  defs=['-DT2825_CERTIFIED'] if active else []
  cmd=[cc,'-O2','-falign-functions=16',*incs,*defs,'-c',str(O/'bridge.S'),'-o',str(obj),'-MMD','-MF',str(dep)]
  rec,rc,out,err=compile_with_receipt(object_path=str(obj),receipt_path=str(O/(name+'.receipt.json')),command=cmd,source_repo=str(R),source_commit=C,depfile=str(dep),depfile_repo_root=str(W),generated_sources=[str(O/'bridge.S')]);(O/(name+'-build.log')).write_text(out+err);assert rc==0,err;shutil.copyfile(obj,O/(name+'.o'))
  if not active:
   for p,target in [(obj,B/(name+'.text')),(R/('out/t2806/baseline-'+mode+'.o'),B/(name+'-base.text'))]:run(['aarch64-linux-gnu-objcopy','-O','binary','--only-section=.text',p,target],name+'-objcopy.log')
   assert (B/(name+'.text')).read_bytes()==(B/(name+'-base.text')).read_bytes()
# Execute the real retained Thor wrapper, not just the adversarial ABI fixture.
real=text.replace('extern uint64_t lift_fast_threadid(uint8_t*,uint64_t,uint64_t,uint64_t) __attribute__((alias("fast")));','extern uint64_t lift_fast_threadid(uint8_t*,uint64_t,uint64_t,uint64_t);')
real=real.replace('int main(int argc,char**argv){','int fixture_main(int argc,char**argv){')
real += r'''
extern unsigned long long lift_tier2_counts[7];
#ifndef TEST_MISSING_SLOT
int me1_current_slot(void){return (int)fast_value-0x100;}
#endif
int main(int argc,char **argv){
 fixture_main(argc,argv);external_entry=0;lift_fast_tbl[0]=(uintptr_t)lift_fast_threadid|1;
 lift_tier2_counts[0]=0;
#ifdef TEST_MISSING_SLOT
 expected_site=0x1000;fp_return=0;rebind=1;nest=1;
 for(unsigned n=0;n<16;n++)once(n,n&3);
 assert(lift_tier2_counts[0]==0);
#else
 pthread_t ts[8];for(uintptr_t t=0;t<8;t++)assert(!pthread_create(&ts[t],0,pilot_worker,(void*)t));
 for(unsigned t=0;t<8;t++)pthread_join(ts[t],0);
 assert(lift_tier2_counts[0]==512);
#endif
 puts("PASS real retained wrapper: TLS slots/counter or missing-slot tagged nested fallback");return 0;
}
'''
(B/'real-bank.c').write_text(real)
wrapper=next(p for p in json.loads((R/'out/t2814/control/receipt.json').read_text())['selected'] if p.endswith('/lift_fast_libc.o'))
for missing in [False,True]:
 name='real-missing' if missing else 'real-slots'
 cmd=['aarch64-linux-gnu-gcc','-static','-O2','-g','-pthread',*incs,'-DT2825_CERTIFIED',*(['-DTEST_MISSING_SLOT'] if missing else []),'-ffunction-sections','-fdata-sections',B/'real-bank.c',B/'registers.S',O/'bridge.S',W/'runtime/bare/guest_context.S',wrapper,'-Wl,--gc-sections','-o',B/name]
 run(cmd,name+'-build.log');tests[name]=run(['qemu-aarch64-static',B/name],name+'-qemu.log');print('QEMU_PASS',name,flush=True)
(O/'build.json').write_text(json.dumps(dict(commit=C,baseline_sha256=sha(base),generator_sha256=sha(W/'scripts/t2825/transform.py'),generated_sha256=sha(O/'bridge.S'),qemu=tests,OFF_text_identical=True,status='PASS_DIRECTED_PARTIAL_DIAGNOSTIC',limits=['Inherited runtime objects retained by hash; no full provenance.','Synthetic slot/return fixture for adversarial ABI; actual wrapper closure and counter checked independently.']),indent=2)+'\n')
