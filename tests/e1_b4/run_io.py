from pathlib import Path
import subprocess,json,sys,resource
p=Path(__file__).resolve().parents[2];s=p/'runtime/switch/source';o=Path(sys.argv[1]);o.mkdir(exist_ok=False);resource.setrlimit(resource.RLIMIT_CORE,(0,0))
# Generate from the current production source through the exact host patch helpers.
import ast
scope={'p':p,'subprocess':subprocess}
tree=ast.parse((p/'tests/e1_b4/run.py').read_text());exec(compile(ast.Module(body=[n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name=='libc'],type_ignores=[]),'<libc generation>','exec'),scope)
raw=scope['libc']((p/'runtime/bare/libc_shims.c').read_text())
raw+='\nint b4_classify(const char*n){LiftMutex*m=service_lock(n);return m==&misc_service_lock?1:m?2:0;}\nunsigned b4_depth(const char*n){LiftMutex*m=service_lock(n);if(!m)return 0;return m->service_owner.depth;}\n'
raw=subprocess.run(['sed','-f',str(p/'runtime/host/host_io_patch.sed')],input=raw,capture_output=True,text=True,check=True).stdout

results=[]
for name,code,expected in [('old-exclusion',raw.replace('#define ME1_IO_HLE_ROUTED 1','#define ME1_IO_HLE_ROUTED 0'),-6),('fixed-exclusion',raw,0)]:
 # Old control must reach the real rank inversion, rather than fail classification assertions.
 fixture=(p/'tests/e1_b4/hle.c').read_text()
 if expected:fixture=fixture.replace(' CHECK(b4_classify("sceUserServiceInitialize")==0);','').replace(' CHECK(b4_classify("scePadInit")==0);CHECK(b4_classify("sceAudioOutInit")==0);','').replace(' CHECK(b4_classify("sceImeOpen")==0);CHECK(b4_classify("localeconv")==0);','')
 source=o/(name+'.c');source.write_text(code);test=o/(name+'-fixture.c');test.write_text(fixture);exe=o/name
 cmd=['aarch64-linux-gnu-gcc','-static','-O2','-g','-pthread','-fshort-wchar','-DLIFT_SYNC_CHECKS','-DME1_HOST_BENCH','-DME1_SERVICE_TEST','-DB4_IO_ONLY','-DME1_IO_NO_MAILBOX','-I'+str(s),'-I'+str(p/'runtime/bare'),str(test),str(source),str(s/'lift_hle_io.c'),str(s/'lift_sync.c'),str(s/'lift_2c0.c'),str(p/'runtime/bare/guest_context.c'),'-o',str(exe)]
 q=subprocess.run(cmd,capture_output=True,text=True);(o/(name+'-build.log')).write_text(q.stdout+q.stderr);assert q.returncode==0,q.stderr
 q=subprocess.run(['qemu-aarch64-static','-cpu','max',str(exe)],capture_output=True,text=True,timeout=30);(o/(name+'.log')).write_text(q.stdout+q.stderr);assert q.returncode==expected,(name,q.returncode,q.stdout,q.stderr)
 results.append(dict(name=name,expected=expected,rc=q.returncode,command=cmd));print(name,q.returncode,flush=True)
(o/'results.json').write_text(json.dumps(results,indent=2))
