from pathlib import Path
import subprocess,json,sys,resource,importlib.util
r=Path(__file__).resolve().parents[2];d=r/'tests/t54_heap_writes';o=Path(sys.argv[1]);o.mkdir(parents=True,exist_ok=False);resource.setrlimit(resource.RLIMIT_CORE,(0,0))
spec=importlib.util.spec_from_file_location('t54_prepare',d/'prepare.py');p=importlib.util.module_from_spec(spec);spec.loader.exec_module(p);rows=[]
def run(cmd,label,expected=0):
 if cmd[0]=='qemu-aarch64-static':
  for proc in Path('/proc').iterdir():
   if proc.name.isdigit():
    try:first=(proc/'cmdline').read_bytes().split(b'\0')[0]
    except OSError:continue
    assert b'qemu-aarch64' not in first,'QEMU occupied'
 q=subprocess.run(list(map(str,cmd)),capture_output=True,text=True,timeout=120);(o/(label+'.log')).write_text(q.stdout+q.stderr);rows.append(dict(name=label,command=list(map(str,cmd)),rc=q.returncode,expected=expected));(o/'results.json').write_text(json.dumps(rows,indent=2)+'\n');print(label,q.returncode,flush=True);assert q.returncode==expected,(q.stdout+q.stderr)[-3000:]
for variant in ['candidate','baseline']:
 def source(n):return (r/n).read_text() if variant=='candidate' else subprocess.check_output(['git','-C',str(r),'show','4232ac3e:'+n]).decode()
 (o/(variant+'-libc.c')).write_text(p.libc_source(source('runtime/bare/libc_shims.c')));(o/(variant+'-heap.c')).write_text(p.core_source(source('runtime/switch/source/lift_heap.c')))
ids=['malloc','malloc-zero','free-links','reuse','calloc','calloc-zero','calloc-overflow','zero-env','realloc-move','realloc-grow','realloc-shrink','realloc-zero','realloc-oom','realloc-overflow','align','align-bad','aligned-move','aligned-oom','posix','posix-oom','stats','bad-free','bad-realloc','posix-wrap']
for arch,cc,launch in [('host','gcc',[]),('aarch64','aarch64-linux-gnu-gcc',['qemu-aarch64-static','-cpu','max'])]:
 flags=['-O2','-g','-pthread','-fshort-wchar','-ffunction-sections','-fdata-sections','-DME1_SERVICE_TEST','-DME1_HOST_BENCH','-DLIFT_SYNC_CHECKS','-DLIFT_GUEST_STORE_LEASE','-DLIFT_VIDEOCORE','-DME1_HOST_VC_MOCK','-I'+str(r/'runtime/bare'),'-I'+str(r/'runtime/switch/source'),'-I/home/icasula/e1-t40-game/artifacts/out/codex-imports/final','-I'+str(d)]
 model=[]
 for part in ['libc','heap']:
  obj=o/(arch+'-model-'+part+'.o');run([cc,*flags,'-DLIFT_GUEST_STORE_CPU_ONLY',*p.model_flags(),'-c',o/('candidate-'+part+'.c'),'-o',obj],arch+'-model-'+part+'-build');model.append(obj)
 for variant in ['candidate','baseline']:
  objs=[]
  for part in ['libc','heap']:
   obj=o/(arch+'-'+variant+'-'+part+'.o');run([cc,*flags,'-c',o/(variant+'-'+part+'.c'),'-o',obj],arch+'-'+variant+'-'+part+'-build');objs.append(obj)
  exe=o/(arch+'-'+variant);run([cc,*flags,'-static',d/'contract.c',d/'support.c',d/'cases.c',r/'runtime/switch/source/lift_heap_core.c',r/'runtime/switch/source/lift_sync.c',*objs,*model,'-Wl,--gc-sections','-Wl,--wrap=pthread_mutex_lock','-Wl,--wrap=pthread_cond_wait','-Wl,--wrap=printf','-o',exe],arch+'-'+variant+'-link')
  for route in ['core','fast','bare']:
   for case in ids:
    if route=='bare' and case=='zero-env':continue
    if variant=='baseline' and route!='bare' and case=='posix-wrap':continue
    expected=20 if variant=='baseline' and route=='bare' and case in ['aligned-move','realloc-overflow'] else 0
    run([*launch,exe,route,case],arch+'-'+variant+'-'+route+'-'+case,expected)
   run([*launch,exe,route,'concurrent'],arch+'-'+variant+'-'+route+'-concurrent')
   if variant=='candidate':
    run([*launch,exe,route,'blocked'],arch+'-'+route+'-blocked')
    run([*launch,exe,route,'blocked-output'],arch+'-'+route+'-blocked-output')
    for case,phases in [('malloc',[1]),('calloc',[1]),('realloc-move',[1]),('aligned-move',[1]),('posix',[1,2]),('stats',[1,2])]:
     for phase in phases:
      for token in ['zero','max']:run([*launch,exe,route,case,str(phase),token],arch+'-'+route+'-'+case+'-'+str(phase)+'-'+token,77)
 for route in ['core','fast','bare']:
  for case in ids:
   if route=='bare' and case in ['zero-env','aligned-move','realloc-overflow']:continue
   if route!='bare' and case=='posix-wrap':continue
   a=o/(arch+'-candidate-'+route+'-'+case+'.log');b=o/(arch+'-baseline-'+route+'-'+case+'.log');aa=[x for x in a.read_text().splitlines() if x.startswith('T54_CASE ')];bb=[x for x in b.read_text().splitlines() if x.startswith('T54_CASE ')];assert aa==bb,(arch,route,case,aa,bb)
 print(arch,'BASELINE_TRACES_IDENTICAL',flush=True)
