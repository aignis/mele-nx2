"""Run in WSL: python3 run.py CANONICAL_PACKAGE SOURCES_DIR. Outputs outside /home."""
from pathlib import Path
import sys,subprocess,json,hashlib,time
O=Path(sys.argv[1]);T=Path(sys.argv[2]);S=O/'source';B=S/'runtime/bare';H=S/'runtime/switch/source';E=O/'effective-overlay'
results=[]
for name,ctx,cb in [('base',B/'guest_context.c',B/'guest_call.S'),('effective',E/'guest_context.c',E/'guest_call.S')]:
 exe=O/('contract-'+name)
 cmd=['aarch64-linux-gnu-gcc','-static','-O2','-pthread','-ffunction-sections','-fdata-sections','-I'+str(S),'-I'+str(B),'-I'+str(H),str(T/'contract.c'),str(T/'consumer.S'),str(ctx),str(B/'guest_context.S'),str(cb),'-Wl,--gc-sections','-o',str(exe)]
 start=time.time();r=subprocess.run(cmd,capture_output=True,text=True);(O/(name+'-build.log')).write_text(r.stdout+r.stderr);assert r.returncode==0,r.stderr[-2000:]
 r=subprocess.run(['qemu-aarch64-static','-cpu','max',str(exe)],capture_output=True,text=True,timeout=55);(O/(name+'-test.log')).write_text(r.stdout+r.stderr);assert r.returncode==0,r.stdout+r.stderr
 results.append(dict(inputs={str(p):hashlib.sha256(p.read_bytes()).hexdigest() for p in [T/'contract.c',T/'consumer.S',ctx,B/'guest_context.S',cb,H/'lift_threads.c',S/'profiler.h']},compiler=subprocess.check_output(['aarch64-linux-gnu-gcc','--version'],text=True).splitlines()[0],qemu=subprocess.check_output(['qemu-aarch64-static','--version'],text=True).splitlines()[0],name=name,status='PASS_EXPECTED_POSITIVE_AND_NEGATIVE',command=cmd,exe_sha256=hashlib.sha256(exe.read_bytes()).hexdigest(),duration_seconds=time.time()-start,stdout=r.stdout,stubs=['pf_event no-op','pf_activate returns -2 (rejection injection)','pf_reset no-op','pf_bridge skips inline record preserving registers','lift_2c0_bind no-op'],scheduler='real bind/complete/activate_main from dbf62b5; fixture reserves slots manually, not create/OS launch'))
(O/'test-results.json').write_text(json.dumps(results,indent=2)+'\n');print([(r['name'],r['status']) for r in results])
