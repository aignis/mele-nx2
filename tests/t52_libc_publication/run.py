from pathlib import Path
import subprocess,json,sys,resource,importlib.util
r=Path(__file__).resolve().parents[2];d=r/'tests/t52_libc_publication';o=Path(sys.argv[1]);o.mkdir(parents=True,exist_ok=False);resource.setrlimit(resource.RLIMIT_CORE,(0,0))
spec=importlib.util.spec_from_file_location('t52_prepare',d/'prepare.py');p=importlib.util.module_from_spec(spec);spec.loader.exec_module(p)
rows=[]
def run(cmd,label,expected=0):
 if cmd[0]=='qemu-aarch64-static':
  for proc in Path('/proc').iterdir():
   if proc.name.isdigit():
    try:first=(proc/'cmdline').read_bytes().split(b'\0')[0]
    except OSError:continue
    assert b'qemu-aarch64' not in first,'QEMU occupied'
 q=subprocess.run(list(map(str,cmd)),capture_output=True,text=True,timeout=120);(o/(label+'.log')).write_text(q.stdout+q.stderr);rows.append(dict(name=label,command=list(map(str,cmd)),rc=q.returncode,expected=expected));(o/'results.json').write_text(json.dumps(rows,indent=2)+'\n');print(label,q.returncode,flush=True);assert q.returncode==expected,(q.stdout+q.stderr)[-3000:]
for variant in ['candidate','baseline']:
 def source(name):return (r/name).read_text() if variant=='candidate' else subprocess.check_output(['git','-C',str(r),'show','d1f382b7:'+name]).decode()
 (o/(variant+'-libc.c')).write_text(p.generate_libc(r,source('runtime/bare/libc_shims.c')))
 (o/(variant+'-fast.c')).write_text(p.fast_source(source('runtime/switch/source/lift_fast_libc.c')))
 (o/(variant+'-dispatch.c')).write_text(source('runtime/switch/source/lift_dispatch.c'))
for arch,cc,launch in [('host','gcc',[]),('aarch64','aarch64-linux-gnu-gcc',['qemu-aarch64-static','-cpu','max'])]:
 asm=[]
 if arch=='aarch64':
  gen=subprocess.run(['python3','-B',str(r/'scripts/gen_fast_trampoline.py')],input=(r/'runtime/bare/trampoline.S').read_text(),capture_output=True,text=True,check=True).stdout;(o/'trampoline.S').write_text(gen)
  asm=[d/'trampoline.c',d/'context.S',r/'tests/e2_fast_libc/trampoline_test.S',o/'trampoline.S']
 routes=['fast','outer','bare']+(['fast-plt','outer-plt'] if arch=='aarch64' else [])
 flags=['-O2','-g','-pthread','-ffunction-sections','-fdata-sections','-fshort-wchar','-DME1_SERVICE_TEST','-DME1_HOST_BENCH','-DLIFT_SYNC_CHECKS','-DLIFT_VIDEOCORE','-DME1_HOST_VC_MOCK','-DLIFT_GUEST_STORE_LEASE','-I'+str(r/'runtime/bare'),'-I'+str(r/'runtime/switch/source'),'-I/home/icasula/e1-t40-game/artifacts/out/codex-imports/final','-I'+str(d)]
 for variant in ['candidate','baseline']:
  objs=[]
  for part in ['libc','fast','dispatch']:
   obj=o/(arch+'-'+variant+'-'+part+'.o');run([cc,*flags,'-c',o/(variant+'-'+part+'.c'),'-o',obj],arch+'-'+variant+'-'+part+'-build');objs.append(obj)
  exe=o/(arch+'-'+variant);run([cc,*flags,*(['-DT52_BASELINE'] if variant=='baseline' else []),'-static',d/'contract.c',d/'support.c',d/'cases.c',r/'runtime/switch/source/lift_sync.c',*asm,*objs,'-Wl,--gc-sections','-Wl,--wrap=pthread_mutex_lock','-o',exe],arch+'-'+variant+'-link')
  for route in routes:run([*launch,exe,route],arch+'-'+variant+'-'+route)
  if variant=='candidate':
   for route in routes:
    for name in ['memcpy','memmove','memset']:
     for token in ['zero','max','held']:run([*launch,exe,route,name+'-64',token],arch+'-'+route+'-'+name+'-'+token,77)
 for route in routes:assert (o/(arch+'-candidate-'+route+'.log')).read_bytes()==(o/(arch+'-baseline-'+route+'.log')).read_bytes(),(arch,route)
 print(arch,'BASELINE_TRACES_IDENTICAL',flush=True)
