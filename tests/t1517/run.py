from pathlib import Path
import subprocess,json,time,sys,hashlib
O=Path(sys.argv[1]).resolve() if len(sys.argv)>1 else Path(__file__).resolve().parent.parent;W=Path('/home/icasula/e1-t1517-safe-dispatch/runtime/bare');T=O/'tests';results=[]
def run(name,args,timeout=60):
 r=subprocess.run(args,capture_output=True,text=True,timeout=timeout);(T/(name+'.log')).write_text(r.stdout+r.stderr);assert r.returncode==0,(name,r.returncode,r.stdout,r.stderr);return r.stdout
common=['-pthread','-DLIFT_SAFE_DISPATCH=1','-DLIFT_SAFE_TEST_ONLY=1','-O2','-Wall','-Wextra','-Werror','-I'+str(W)]
for name in ['first','calls','abort-return']:
 args=['aarch64-linux-gnu-gcc','-static',*common,'-DLIFT_SAFE_DISPATCH=1','-DLIFT_SAFE_TEST_ONLY=1',str(T/(name+'.c')),str(T/('first.S' if name=='abort-return' else name+'.S')),str(T/'smash.S'),str(W/'lift_safe_dispatch.c'),str(W/'safe_dispatch_guest.S'),str(W/'guest_context.c'),str(W/'guest_context.S'),'-o',str(T/(name+'-arm'))]
 if name=='first':args.insert(-2,str(W/'lift_safe_terminal.c'))
 run(name+'-build',args);args=['qemu-aarch64-static','-cpu','max,sve=off',str(T/(name+'-arm'))];
 if name=='first':args.append(str(T/'fault-context.txt'))
 output=run(name,args);results.append(dict(name=name,status='PASS',output=output,binary_sha256=hashlib.sha256((T/(name+'-arm')).read_bytes()).hexdigest()))
for cc,name,extra in [('gcc','core-host',['-fsanitize=address,undefined','-fno-omit-frame-pointer']),('aarch64-linux-gnu-gcc','core-arm',['-static'])]:
 run(name+'-build',[cc,*common,'-Wno-misleading-indentation','-pthread',*extra,str(T/'core.c'),str(W/'lift_safe_dispatch.c'),'-o',str(T/name)])
 output=run(name,[str(T/name)] if cc=='gcc' else ['qemu-aarch64-static','-cpu','max,sve=off',str(T/name)]);results.append(dict(name=name,status='PASS',output=output))
P=Path('/home/icasula/e2-t1214-profiler/runtime/switch/profiler')
for cc,name,extra in [('gcc','profiler-host',['-fsanitize=address,undefined']),('aarch64-linux-gnu-gcc','profiler-arm',['-static'])]:
 run(name+'-build',[cc,*common,'-Wno-misleading-indentation','-I'+str(P),*extra,str(T/'profiler.c'),str(W/'lift_safe_profiler.c'),str(P/'profiler.c'),'-o',str(T/name)])
 output=run(name,[str(T/name)] if cc=='gcc' else ['qemu-aarch64-static','-cpu','max,sve=off',str(T/name)]);results.append(dict(name=name,status='PASS',output=output))
(T/'results.json').write_text(json.dumps(results,indent=2));print(json.dumps(results))
