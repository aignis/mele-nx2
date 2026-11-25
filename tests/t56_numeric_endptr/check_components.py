from pathlib import Path
import subprocess,json,sys,os,resource,importlib.util
r=Path(__file__).resolve().parents[2];d=r/'tests/t56_numeric_endptr';out=Path(sys.argv[1]);out.mkdir(parents=True,exist_ok=False);resource.setrlimit(resource.RLIMIT_CORE,(0,0));rows=[]
def run(cmd,label,cwd=None,env=None):
 if cmd[0]=='qemu-aarch64-static':
  for p in Path('/proc').iterdir():
   if p.name.isdigit():
    try:first=(p/'cmdline').read_bytes().split(b'\0')[0]
    except OSError:continue
    assert b'qemu-aarch64' not in first,'QEMU occupied'
 q=subprocess.run(list(map(str,cmd)),cwd=cwd,env=env,capture_output=True,text=True,timeout=120);(out/(label+'.log')).write_text(q.stdout+q.stderr);rows.append(dict(name=label,command=list(map(str,cmd)),rc=q.returncode));(out/'results.json').write_text(json.dumps(rows,indent=2)+'\n');print(label,q.returncode,flush=True);assert not q.returncode,(q.stdout+q.stderr)[-3000:]
spec=importlib.util.spec_from_file_location('t56_prepare',d/'prepare.py');p=importlib.util.module_from_spec(spec);spec.loader.exec_module(p);s=p.generate_libc(r,(r/'runtime/bare/libc_shims.c').read_text());s+='\nint b4_classify(const char*n){LiftMutex*m=service_lock(n);return m==&misc_service_lock?1:m?2:0;}\nunsigned b4_depth(const char*n){LiftMutex*m=service_lock(n);return m?m->service_owner.depth:0;}\n';(out/'b4-libc.c').write_text(s)
for arch,cc,launch in [('host','gcc',[]),('aarch64','aarch64-linux-gnu-gcc',['qemu-aarch64-static','-cpu','max'])]:
 cmd=[cc,'-O1','-g','-pthread','-fshort-wchar','-DLIFT_SYNC_CHECKS','-DME1_HOST_BENCH','-DME1_SERVICE_TEST','-DME1_EXECUTE_ONCE_TEST','-I'+str(r/'runtime/switch/source'),'-I'+str(r/'runtime/bare'),r/'tests/e1_b4/hle.c',out/'b4-libc.c',r/'runtime/switch/source/lift_sync.c',r/'runtime/switch/source/lift_2c0.c',r/'runtime/bare/guest_context.c',*(['-static'] if arch=='aarch64' else []),'-o',out/(arch+'-b4')];run(cmd,arch+'-b4-build');run([*launch,out/(arch+'-b4')],arch+'-b4')
run(['python3','-B',r/'tests/test_fios_contract.py'],'legacy-fios')
cmd=['make','-n','-B','-C',r/'runtime/host','GUEST_STORE_LEASE=1','GUEST_STORE_CPU_ONLY=1','VC_MOCK=1','ARTIFACT_ROOT=/home/icasula/e1-t40-game/artifacts','GUEST_STORE_THUNKS=/home/icasula/e1-t40-evidence/corpus/guest_store_thunks.S','build/sw_libc_shims.o','build/sw_libm_shims.o','build/lift_heap.o'];run(cmd,'host-make')
s=(out/'host-make.log').read_text();assert '-c build/sw_libc_shims.c -o build/sw_libc_shims.o' in s;assert '-c '+str(r/'runtime/switch/source/lift_heap.c')+' -o' in s
work=out/'build-runtime-lift';work.mkdir();run(['make','-n','-B','-f',r/'runtime/switch/Makefile.runtime-lift','TOPDIR='+str(r/'runtime/switch'),'ROOT='+str(r),'ME1_NATIVE_2CORE=1','sw_libc_shims.o','sw_libm_shims.o','lift_heap.o'],'switch-make',work,{**os.environ,'DEVKITPRO':'/opt/devkitpro'})
s=(out/'switch-make.log').read_text();assert '-c sw_libc_shims.c -o sw_libc_shims.o' in s;assert '-c '+str(r/'runtime/switch/source/lift_heap.c')+' -o' in s

assert '-c sw_libm_shims.c -o sw_libm_shims.o' in (out/'switch-make.log').read_text()
assert '-c build/sw_libm_shims.c -o build/sw_libm_shims.o' in (out/'host-make.log').read_text()
for arch,cc,launch in [('host','gcc',[]),('aarch64','aarch64-linux-gnu-gcc',['qemu-aarch64-static','-cpu','max'])]:
 run([cc,'-O2','-g',r/'tests/hle/libm_test.c',r/'runtime/bare/libm_shims.c',*(['-static'] if arch=='aarch64' else []),'-lm','-o',out/(arch+'-libm')],arch+'-libm-build')
 run([*launch,out/(arch+'-libm')],arch+'-libm')
