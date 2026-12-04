"""Reuse cache register patterns for adversarial slow dispatch; never run stress."""
import argparse,subprocess,json,hashlib,resource
resource.setrlimit(resource.RLIMIT_CORE,(0,0))
from pathlib import Path
ap=argparse.ArgumentParser();ap.add_argument('--stats-off',action='store_true');ap.add_argument('--cache',choices=['none','legacy','row'],default='none');ap.add_argument('--out',type=Path,required=True);a=ap.parse_args();a.out.mkdir(parents=True,exist_ok=False)
r=Path(__file__).resolve().parents[2];bank=r/'tests/arm64/indirect'
c=(bank/'cache_contract.c').read_text();c=c[:c.index('int main(void)')]
c=c.replace('unsigned lift_quota_left=100,lift_fast_diag_block,recomp_sample_enabled;','__thread unsigned lift_quota_left=100; __thread unsigned lift_preemptive_mode; unsigned lift_fast_diag_block=1,recomp_sample_enabled;')
c='\n'.join(l for l in c.splitlines() if not l.startswith('void *recomp_lookup_guest') and not l.startswith('uint64_t me1_diag_block'))
# The old inspect() is hit-only. Slow path scratch and internal LR differ by contract.
c=c[:c.index('static void inspect')]+r"""
extern uint64_t entry_sp, target_sp;
static void inspect_slow(uint64_t rip,int jump){
 assert(captured.x[0]==rip);
 for(unsigned i=8;i<=29;i++)if(i!=16 && i!=17 && i!=18)assert(captured.x[i]==(0x1234babecafe0000ull | i*101u));
 assert(captured.x[16]==(uint64_t)(uintptr_t)cache_target);
 assert(jump ? captured.x[30]==expected_lr : captured.x[30]!=expected_lr);
 assert(target_sp==entry_sp-(jump?0:608));
 assert(captured.nzcv==0xa0000000);
 /* Dispatch saves SIMD data but does not save FP environment on slow lookup. */
 #ifdef PROBE_FPENV
 assert(captured.fpcr==0x800000 && captured.fpsr==0x81);
#else
 assert(captured.fpcr==0x400000 && captured.fpsr==0x10);
#endif
 for(unsigned q=0;q<32;q++)for(unsigned b=0;b<16;b++)assert(captured.q[q][b]==q+1);
 unsigned char *ctx=(unsigned char*)test_context;
 assert(*(uint64_t*)(ctx+0x330)==0xa0000000);
 assert(ctx[0x98]==0 && ctx[0x99]==0 && ctx[0x9a]==1 && ctx[0x9b]==0);
 assert(ctx[0x9c]==1 && ctx[0x9d]==1 && ctx[0x9e]==1);
}
int main(void){
 unsigned char *ctx=(unsigned char*)test_context;ctx[0x9c]=ctx[0x9d]=ctx[0x9e]=1;
 cache_call(0x100);inspect_slow(0x100,0);
 cache_jump(0x100);inspect_slow(0x100,1);
 puts("SLOW_CLOBBER_PASS call=1 jump=1 x8-x15=full q0-q31=full NZCV=preserved context_flags=pass FPENV=expected");
}
"""
(a.out/'slow.c').write_text(c)
s=(bank/'cache_fixture.S').read_text()
for i in list(range(8,16))+list(range(19,30)):
 s=s.replace(f' mov x{i},#{i*101}\n',f' movz x{i},#{i*101}\n movk x{i},#0xcafe,lsl #16\n movk x{i},#0xbabe,lsl #32\n movk x{i},#0x1234,lsl #48\n')
s=s.replace('cache_target:\n','cache_target:\n stp x16,x17,[sp,#-16]!\n mov x17,sp\n add x17,x17,#16\n adrp x16,target_sp\n str x17,[x16,:lo12:target_sp]\n ldp x16,x17,[sp],#16\n',1)
s=s.replace(' b _recomp_indirect_', ' mov x16,sp\n adrp x17,entry_sp\n str x16,[x17,:lo12:entry_sp]\n b _recomp_indirect_')
s+='\n.bss\n.balign 8\n.global entry_sp,target_sp\nentry_sp: .zero 8\ntarget_sp: .zero 8\n.text\n'
# Legal AAPCS clobber: d8-d15 and x18-x29 survive, x0 carries return value.
clobber=''.join(f' mov x{i},#{0xd000+i}\n' for i in range(1,18))
clobber+=''.join(f' movi v{i}.16b,#0xad\n' for i in list(range(8))+list(range(16,32)))
clobber+=' mov x1,#0xbabe\n'+''.join(f' ins v{i}.d[1],x1\n' for i in range(8,16))
clobber+='#ifdef PROBE_FPENV\n mov x1,#0x800000\n msr fpcr,x1\n mov x1,#0x81\n msr fpsr,x1\n#endif\n msr nzcv,xzr\n ret\n'
s+='.global recomp_lookup_guest,me1_diag_block\nme1_diag_block:\n'+clobber+'recomp_lookup_guest:\n adrp x0,cache_target\n add x0,x0,:lo12:cache_target\n'+clobber
if a.cache=='row':s+='\n.global recomp_lookup_guest_row\n.set recomp_lookup_guest_row,recomp_lookup_guest\n'
(a.out/'slow.S').write_text(s)
dispatch=(r/'runtime/bare/dispatch_guest.S').read_text()
reports=[]
# Single mutations must be detected, not merely compile or time out.
for name,source,expected in [('production',dispatch,0),('fp-env-observation',dispatch,0),('negative-gpr',dispatch.replace('ldp  x8,  x9,  [sp, #32]','nop'),-6),('negative-vector',dispatch.replace('ldp  q30, q31, [sp, #576]','nop'),-6),('negative-flags',dispatch.replace('msr  nzcv, x2','msr  nzcv, xzr'),-6)]:
 bridge=a.out/(name+'.S');bridge.write_text(source)
 exe=a.out/name
 cmd=['aarch64-linux-gnu-gcc','-static','-no-pie','-O2','-I'+str(r/'runtime/bare'),str(a.out/'slow.c'),str(a.out/'slow.S'),str(bridge),'-o',str(exe)]
 if a.cache!='none':cmd[1:1]=['-DLIFT_INDIRECT_CACHE']+([] if a.stats_off else ['-DLIFT_INDIRECT_STATS'])+(['-DLIFT_INDIRECT_ROW_CACHE'] if a.cache=='row' else [])
 if name=='fp-env-observation':cmd.insert(1,'-DPROBE_FPENV')
 b=subprocess.run(cmd,capture_output=True,text=True);(a.out/(name+'.build.log')).write_text(b.stdout+b.stderr)
 if b.returncode:raise RuntimeError('build failed '+name)
 x=subprocess.run(['qemu-aarch64-static','-cpu','max',str(exe)],capture_output=True,text=True,timeout=5)
 (a.out/(name+'.log')).write_text(x.stdout+x.stderr)
 passed=x.returncode==expected and ('SLOW_CLOBBER_PASS' in x.stdout if expected==0 else 'Assertion' in x.stderr)
 reports.append(dict(case=name,rc=x.returncode,expected_rc=expected,status='PASS' if passed else 'FAIL',source_sha256=hashlib.sha256(source.encode()).hexdigest()))
 print(name,reports[-1]['status'],x.stdout.strip(),flush=True)
(a.out/'results.json').write_text(json.dumps(reports,indent=2)+'\n')
assert all(x['status']=='PASS' for x in reports)
