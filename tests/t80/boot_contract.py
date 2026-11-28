"""Reuse full-state indirect fixture; force every call/jump through the slow path."""
from pathlib import Path
import subprocess,argparse,json
r=Path(__file__).resolve().parents[2]
p=argparse.ArgumentParser();p.add_argument('--out',type=Path,required=True);a=p.parse_args()
subprocess.run(['python3',str(r/'tests/t80/indirect.py'),'--out',str(a.out)],check=True)
s=(a.out/'cache.c').read_text().replace('for(unsigned i=1;i<30;i++)if(i!=16 && i!=18)', 'for(unsigned i=8;i<30;i++)if(i!=16 && i!=17 && i!=18)');
# Slow bridge ABI clobbers x1-x7/x17; fast-hit fixture previously checks those too.
s=s[:s.index('int main(void)')]+'''int main(void){
 for(unsigned i=0;i<100;i++){
  uint64_t rip=(i&1)?0x100:0x1000100;
  if(i&2)cache_call(rip);else cache_jump(rip);
  inspect(rip);assert(lookups==i+1 && diag_calls==i+1);
 }
 puts("FORCE_SLOW live GPR SIMD NZCV FPCR FPSR and100 slow lookups PASS");return 0;
}
'''
(a.out/'slow.c').write_text(s);exe=a.out/'slow-contract'
cmd=['aarch64-linux-gnu-gcc','-static','-no-pie','-pthread','-Wl,-Ttext-segment=0x50000000','-O2','-DLIFT_CONTEXT_ASSERT','-DLIFT_CONTEXT_POISON','-DLIFT_INDIRECT_CACHE','-DLIFT_INDIRECT_ROW_CACHE','-DLIFT_INDIRECT_FORCE_SLOW','-I'+str(r/'runtime/bare')]+[str(a.out/x) for x in ['slow.c','cache-fixture.S','alias-cache.S','dispatch_gen.c']]+[str(r/x) for x in ['runtime/bare/dispatch_guest.S','runtime/bare/guest_context.S','runtime/bare/guest_context.c']]+['-o',str(exe)]
x=subprocess.run(cmd,capture_output=True,text=True);(a.out/'slow-build.log').write_text(x.stdout+x.stderr);assert x.returncode==0,x.stderr
x=subprocess.run(['qemu-aarch64-static','-cpu','max',str(exe)],capture_output=True,text=True,timeout=30);(a.out/'slow.log').write_text(x.stdout+x.stderr);assert x.returncode==0,x.stdout+x.stderr
(a.out/'slow-result.json').write_text(json.dumps(dict(command=cmd,stdout=x.stdout,rc=x.returncode),indent=2));print(x.stdout)
