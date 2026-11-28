"""T864/T865: bridge LR and full live-state contract, with bounded mutants.
Run in a fresh absolute --out directory. This validates the harness, not Horizon.
"""
from pathlib import Path
import argparse,hashlib,json,resource,signal,subprocess,sys
r=Path(__file__).resolve().parents[2]
p=argparse.ArgumentParser();p.add_argument('--out',type=Path,required=True);a=p.parse_args()
a.out=a.out.resolve();assert not a.out.exists(),'fresh output required'
a.out.mkdir(parents=True)
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
report=dict(script=str(Path(__file__).resolve()),script_sha256=sha(__file__),commands=[],results=[],scope='Harness only; no physical cause, NRO or FTP',sources={})
def save(): (a.out/'receipt.json').write_text(json.dumps(report,indent=2))
def run(cmd,name,timeout=30):
 cmd=list(map(str,cmd));row=dict(name=name,command=cmd,timeout_seconds=timeout);report['commands'].append(row);save()
 def no_core():resource.setrlimit(resource.RLIMIT_CORE,(0,0))
 try:
  x=subprocess.run(cmd,capture_output=True,text=True,timeout=timeout,preexec_fn=no_core)
  output=x.stdout+x.stderr;row.update(rc=x.returncode,timed_out=False)
 except subprocess.TimeoutExpired as x:
  output=(x.stdout or b'')+(x.stderr or b'');output=output.decode(errors='replace') if isinstance(output,bytes) else output
  row.update(rc=None,timed_out=True)
 log=a.out/(name+'.log');log.write_text(output);row.update(log=str(log),log_sha256=sha(log));save();return row,output
# Existing fixture generator and its unchanged fast/concurrent regression gates.
row,_=run([sys.executable,r/'tests/t80/indirect.py','--out',a.out/'fixtures'],'original-regressions',60)
assert row['rc']==0
f=a.out/'fixtures'
s=(f/'cache.c').read_text();s=s[:s.index('static void inspect')]+r"""
extern void _recomp_indirect_call(void),_recomp_indirect_jump(void);
uint64_t expected_sp,observed_sp,returned_sp;
static void inspect(uint64_t rip,int is_call,int slow){
 assert(captured.x[0]==rip);
 // x1-x7 and x17 are scratch on the slow bridge. Fast paths preserve them.
 for(unsigned i=1;i<30;i++)if(i!=16 && i!=18 && (!slow || (i>=8 && i!=17)))
  assert(captured.x[i]==i*101u);
 assert(captured.x[18]==(uintptr_t)lift_guest_context_current());
 assert(captured.x[16]==(uint64_t)(uintptr_t)(rip==0x100 ? _fn_0x100 : _fn_0x1000100));
 if(slow && is_call){
  assert(captured.x[30]!=(uintptr_t)expected_lr);
  assert(captured.x[30]>(uintptr_t)_recomp_indirect_call);
  assert(captured.x[30]<(uintptr_t)_recomp_indirect_jump);
 }else assert(captured.x[30]==expected_lr);
 assert(observed_sp==expected_sp-((slow && is_call)?624:0));
 assert(returned_sp==expected_sp);
 assert(captured.nzcv==0xa0000000 && captured.fpcr==0x400000 && captured.fpsr==0x10);
 for(unsigned q=0;q<32;q++)for(unsigned b=0;b<16;b++)assert(captured.q[q][b]==q+1);
}
int main(void){
 for(unsigned slow=0;slow<2;slow++)for(unsigned is_call=0;is_call<2;is_call++){
  for(unsigned i=0;i<100;i++){
   uint64_t rip=(i&1)?0x100:0x1000100;
   if(!slow){ // Populate the immutable row using the actual slow lookup.
    lift_fast_diag_block=1;cache_call(rip);inspect(rip,1,1);
   }
   lift_fast_diag_block=slow;lift_quota_left=100;
   unsigned long before=lookups,diag_before=diag_calls;
   if(is_call)cache_call(rip);else cache_jump(rip);
   inspect(rip,is_call,slow);
   assert(lookups==before+slow && diag_calls==diag_before+slow);
  }
  printf("CONTRACT_PASS slow=%u is_call=%u cases=100\n",slow,is_call);fflush(stdout);
 }
 puts("ALL_CONTRACTS_PASS live GPR SP NZCV FPCR FPSR SIMD x18 LR");return 0;
}
"""
(f/'contract.c').write_text(s)
asm=(f/'cache-fixture.S').read_text()
needle=' mov x16,#0xa0000000';assert asm.count(needle)==2
asm=asm.replace(needle,' adrp x16,expected_sp\n mov x17,sp\n str x17,[x16,:lo12:expected_sp]\n mov x17,#1717\n'+needle)
needle=' stp q30,q31,[x16,#752]\n ret';assert asm.count(needle)==1
asm=asm.replace(needle,' stp q30,q31,[x16,#752]\n adrp x16,observed_sp\n mov x17,sp\n str x17,[x16,:lo12:observed_sp]\n ret')
for name in ['call','jump']:
 needle=f'.Lreturn_cache_{name}:\n';assert asm.count(needle)==1
 asm=asm.replace(needle,needle+(' .global fixture_call_return\nfixture_call_return:\n' if name=='call' else '')+' adrp x16,returned_sp\n mov x17,sp\n str x17,[x16,:lo12:returned_sp]\n')
(f/'contract.S').write_text(asm)
source=(r/'runtime/bare/dispatch_guest.S').read_text()
needle='    RELEASE\n    ret\n9:';assert source.count(needle)==1
mutants={'positive':source,'no-release':source.replace(needle,'    nop // injected missing RELEASE\n    ret\n9:',1)}
start=source.index('_recomp_indirect_jump:');head,tail=source[:start],source[start:]
needle='    br   x16';assert tail.count(needle)==1
mutants['jump-lr']=head+tail.replace(needle,'    adrp x30,fixture_call_return\n    add x30,x30,:lo12:fixture_call_return\n'+needle,1)
for name,code in mutants.items():
 d=a.out/name;d.mkdir();src=d/'bridge.S';src.write_text(code);exe=d/'contract'
 cmd=['aarch64-linux-gnu-gcc','-static','-no-pie','-pthread','-Wl,-Ttext-segment=0x50000000','-O2','-DLIFT_CONTEXT_ASSERT','-DLIFT_CONTEXT_POISON','-DLIFT_INDIRECT_CACHE','-DLIFT_INDIRECT_ROW_CACHE','-I'+str(r/'runtime/bare')]
 cmd += [f/x for x in ['contract.c','contract.S','alias-cache.S','dispatch_gen.c']]+[src,r/'runtime/bare/guest_context.S',r/'runtime/bare/guest_context.c','-o',exe]
 row,_=run(cmd,name+'-build',60);assert row['rc']==0
 row,output=run(['qemu-aarch64-static','-cpu','max',exe],name+'-run',3)
 if name=='positive':
  assert row['rc']==0 and output.count('CONTRACT_PASS slow=')==4 and 'ALL_CONTRACTS_PASS' in output
  result='PASS400 plus200 slow priming checks'
 elif name=='no-release':
  assert row['timed_out'],row
  result='DETECTED_TIMEOUT missing RELEASE; killed at3seconds'
 else:
  assert row['rc']==-signal.SIGABRT and 'captured.x[30]==expected_lr' in output,row
  result='DETECTED_ASSERT jump LR differs from caller LR'
 report['results'].append(dict(name=name,result=result,binary_sha256=sha(exe)));save();print(name,result,flush=True)
for p in [Path(__file__),r/'tests/t80/indirect.py',r/'runtime/bare/dispatch_guest.S',r/'runtime/bare/guest_context.S',r/'runtime/bare/guest_context.c',*f.glob('*.c'),*f.glob('*.S')]:report['sources'][str(p)]=sha(p)
report['pass']=True;save()
