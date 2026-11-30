from pathlib import Path
import subprocess,json,hashlib,os
R=Path(__file__).resolve().parents[1];O=R/'out/t1214';Q=O/'qemu';Q.mkdir(exist_ok=True);P=R/'runtime/switch/profiler';T=R/'tests/t1205/switch'
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def run(c,n):
 r=subprocess.run([str(x) for x in c],capture_output=True,text=True);(Q/(n+'.log')).write_text(r.stdout+r.stderr);assert r.returncode==0,(n,r.stderr[-2000:],r.stdout[-1000:]);return dict(command=list(map(str,c)),returncode=r.returncode)
def main():
 # Exercise exact production GCC objects, not a Linux recompilation of the core.
 # Soft TLS reader bridges only the platform thread pointer for the Linux runner.
 (Q/'tls.S').write_text('.text\n.global __aarch64_read_tp\n__aarch64_read_tp:\n mrs x0,tpidr_el0\n ret\n.section .note.GNU-stack,"",%progbits\n')
 members=['profiler.c.o','capture.c.o'];flags=['-static','-O2','-g','-DPF_DEPTH=512','-DPF_RECORDS=8192','-I'+str(P)]
 runs=[]
 runs.append(run(['aarch64-linux-gnu-gcc',*flags,T/'gate.c',Q/'tls.S',*[O/'off'/x for x in members],'-o',Q/'exact-core'],'exact-core-build'))
 for mode in [0,1,2,3,4]:runs.append(run(['qemu-aarch64-static','-cpu','max',Q/'exact-core',mode,Q/('capture-'+str(mode)+'.bin')],'exact-core-'+str(mode)))
 # Reuse approved ABI gate against exact Switch core and bridge objects.
 import sys;sys.path.insert(0,str(R/'tests/t1205'));from transform import transform
 (Q/'fixture.s').write_text(transform((R/'tests/t1205/fixture.s').read_text(),{'fixture_sample'})[0])
 runs.append(run(['aarch64-linux-gnu-gcc',*flags,'-pthread',R/'tests/t1205/gate.c',R/'tests/t1205/fixture_wrapper.S',Q/'fixture.s',Q/'tls.S',O/'off/profiler.c.o',O/'off/bridge.S.o','-o',Q/'exact-bridge'],'exact-bridge-build'))
 for mode in [0,1]:runs.append(run(['qemu-aarch64-static','-cpu','max',Q/'exact-bridge',mode],'exact-bridge-'+str(mode)))
 # Adapt only assertions to the requested 180/45 window; OS shim is test-only.
 text=(T/'adapter_gate.c').read_text().replace('==30*PF_SECOND&&first.duration_ns==30*PF_SECOND','==180*PF_SECOND&&first.duration_ns==45*PF_SECOND')
 assert text!=(T/'adapter_gate.c').read_text();(Q/'adapter_gate.c').write_text(text)
 for on in [0,1]:
  args=['aarch64-linux-gnu-gcc',*flags,'-pthread','-I'+str(T/'fake'),'-I'+str(O/'effective84/home/icasula/e2-t72-all-in-one/runtime/bare'),'-DPF_DELAY_SECONDS=180','-DPF_DURATION_SECONDS=45']+(['-DPF_BUILD_ENABLE=1'] if on else ['-DTEST_OFF'])
  args += [P/'profiler.c',P/'capture.c',P/'switch_capture.c',O/'effective84/home/icasula/e2-t72-all-in-one/runtime/bare/guest_context.c',Q/'adapter_gate.c','-o',Q/('adapter-'+str(on))]
  runs.append(run(args,'adapter-'+str(on)+'-build'))
  for mode in ([1,2,3,4] if on else [0]):runs.append(run(['qemu-aarch64-static','-cpu','max',Q/('adapter-'+str(on)),mode],'adapter-'+str(on)+'-'+str(mode)))
 for mode in [1,3]:runs.append(run(['python3',T/'decode.py',Q/('capture-'+str(mode)+'.bin')],'decode-'+str(mode)))
 result=dict(status='PASS',runs=runs,exact_production_objects={x:sha(O/'off'/x) for x in ['profiler.c.o','capture.c.o','bridge.S.o']},source_adapter_sha256=sha(P/'switch_capture.c'),configuration=dict(delay_seconds=180,duration_seconds=45,hz=100,depth=512,records=8192),scope='Exact production core/capture/bridge objects under Linux soft-TLS shim; adapter source with identical requested window under test-only pthread Horizon shim. No shim linked into NRO. Approved unit suite not repeated.',limits=['No execution of complete NRO or real Horizon syscalls.', 'Partial wall occupancy including waits; no CPU-per-function or full coverage claim.'])
 (Q/'receipt.json').write_text(json.dumps(result,indent=2)+'\n');print('QEMU PAYLOAD PASS',flush=True)
if __name__=='__main__':main()
