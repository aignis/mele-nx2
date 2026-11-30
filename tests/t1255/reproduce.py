from pathlib import Path
import subprocess,json,hashlib,importlib.util,struct,re
R=Path(__file__).resolve().parents[2];O=R/'out/t1255';O.mkdir(parents=True,exist_ok=True)
B=Path('/home/icasula/e2-t1214-profiler');P=B/'runtime/switch/profiler';T=B/'tests/t1205/switch';S=B/'out/t1214/overlay/lift_session.c'
text=S.read_text();a=text.index('int lift_session_fatal_write(');end=text.index('\nint lift_session_failure',a);wrapper=text[a:end]
assert 'pf_switch_failure();' in wrapper
base=(T/'adapter_gate.c').read_text().replace('==30*PF_SECOND&&first.duration_ns==30*PF_SECOND','==180*PF_SECOND&&first.duration_ns==45*PF_SECOND')
insert="""
#ifndef REPAIRED
 mode=2;
#endif
 const char*success="T351_HOST_IMPORT success=1 step=complete VkResult=0";
 assert(lift_session_fatal_write(success,strlen(success))==1);
#ifndef REPAIRED
 for(unsigned i=0;i<20000&&!atomic_load(&closed);i++)usleep(100);
 assert(atomic_load(&closed));pf_switch_stop();
 assert(first.owner==0 && first.guest_ns==0 && first.start_ns==180*PF_SECOND);
 assert(last.owner==0 && last.guest_ns==0 && last.actual_start_ns==0 && last.ticks==0);
 assert(last.state==PC_PARTIAL && last.reason==PC_FATAL && last.count==0);
 puts("PASS reproduced success diagnostic closes profiler before principal: state=4 reason=1 owner=0 actual_start=0");return 0;
#endif
"""
base=base.replace(' pf_switch_principal();pf_event',insert+' pf_switch_principal();pf_event')
prefix='static int fatal_fd=1,emergency_fd=2;\nstatic int raw_record(int fd,const char*p,size_t n){(void)fd;(void)p;(void)n;return 1;}\n'
base=base.replace('int main(int argc',prefix+wrapper+'\nint main(int argc')
(O/'gate.c').write_text(base)
results=[]
for fix in [False,True]:
 code=base.replace('pf_switch_failure();/* Fatal batches','/* Fatal batches') if fix else base
 source=O/('repaired.c' if fix else 'original.c');source.write_text(code);exe=source.with_suffix('')
 args=['aarch64-linux-gnu-gcc','-static','-O2','-g','-pthread','-DPF_DEPTH=512','-DPF_RECORDS=8192','-DPF_BUILD_ENABLE=1','-DPF_DELAY_SECONDS=180','-DPF_DURATION_SECONDS=45','-I'+str(P),'-I'+str(T/'fake'),'-I'+str(B/'out/t1214/effective84/home/icasula/e2-t72-all-in-one/runtime/bare')]+(['-DREPAIRED'] if fix else [])+[str(P/n) for n in ['profiler.c','capture.c','switch_capture.c']]+[str(B/'out/t1214/effective84/home/icasula/e2-t72-all-in-one/runtime/bare/guest_context.c'),str(source),'-o',str(exe)]
 z=subprocess.run(args,capture_output=True,text=True);(O/(source.stem+'-build.log')).write_text(z.stdout+z.stderr);assert z.returncode==0,z.stderr
 z=subprocess.run(['qemu-aarch64-static','-cpu','max',str(exe),'1'],capture_output=True,text=True);(O/(source.stem+'-run.log')).write_text(z.stdout+z.stderr);assert z.returncode==0,z.stderr
 results.append(dict(repaired_test_copy=fix,stdout=z.stdout,command=args));print(z.stdout,flush=True)
 if fix:
  z=subprocess.run(['qemu-aarch64-static','-cpu','max',str(exe),'2'],capture_output=True,text=True);(O/'repaired-explicit-fatal.log').write_text(z.stdout+z.stderr);assert z.returncode==0,z.stderr;results.append(dict(control='Explicit pf_switch_failure still closes partial',stdout=z.stdout))
(O/'receipt.json').write_text(json.dumps(dict(status='PASS',scope='Exact producer sources in test-only Linux pthread Horizon shim; exact extracted transport wrapper with stubbed successful raw I/O. Repair only in test copy, no runtime changes.',results=results,source_sha256={str(p):hashlib.sha256(p.read_bytes()).hexdigest() for p in [S,P/'capture.c',P/'capture.h',P/'switch_capture.c']}),indent=2))
