from pathlib import Path
import subprocess,json,sys,resource,importlib.util
r=Path(__file__).resolve().parents[2];d=r/'tests/t56_numeric_endptr';o=Path(sys.argv[1]);o.mkdir(parents=True,exist_ok=False);resource.setrlimit(resource.RLIMIT_CORE,(0,0))
spec=importlib.util.spec_from_file_location('t56_prepare',d/'prepare.py');p=importlib.util.module_from_spec(spec);spec.loader.exec_module(p)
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
 def source(name):return (r/name).read_text() if variant=='candidate' else subprocess.check_output(['git','-C',str(r),'show','1eba7292:'+name]).decode()
 (o/(variant+'-libc.c')).write_text(p.generate_libc(r,source('runtime/bare/libc_shims.c')))
 (o/(variant+'-dispatch.c')).write_text(source('runtime/switch/source/lift_dispatch.c'))
 (o/(variant+'-fast.c')).write_text(p.fast_source(source('runtime/switch/source/lift_fast_libc.c')))
 (o/(variant+'-math.c')).write_text(p.math_source(source('runtime/bare/libm_shims.c')))
for arch,cc,launch in [('host','gcc',[]),('aarch64','aarch64-linux-gnu-gcc',['qemu-aarch64-static','-cpu','max'])]:
 asm=[]
 routes=['bare','outer','math']+(['outer-plt'] if arch=='aarch64' else [])
 if arch=='aarch64':
  gen=subprocess.run(['python3','-B',str(r/'scripts/gen_fast_trampoline.py')],input=(r/'runtime/bare/trampoline.S').read_text(),capture_output=True,text=True,check=True).stdout;(o/'trampoline.S').write_text(gen)
  asm=[d/'trampoline.c',d/'context.S',d/'enter.S',o/'trampoline.S']
 flags=['-O2' ,'-g','-pthread','-ffunction-sections','-fdata-sections','-fshort-wchar','-DME1_SERVICE_TEST','-DME1_HOST_BENCH','-DLIFT_SYNC_CHECKS','-DLIFT_VIDEOCORE','-DME1_HOST_VC_MOCK','-I'+str(r/'runtime/bare'),'-I'+str(r/'runtime/switch/source'),'-I/home/icasula/e1-t40-game/artifacts/out/codex-imports/final','-I'+str(d)]
 for variant,mode in [('baseline','lease'),('candidate','lease'),('candidate','cooperative'),('candidate','cpu-only')]:
  name=arch+'-'+variant+'-'+mode;extra=[] if mode=='cooperative' else ['-DLIFT_GUEST_STORE_LEASE'];extra+=['-DLIFT_GUEST_STORE_CPU_ONLY'] if mode=='cpu-only' else [];objs=[]
  for part in ['libc','dispatch','fast','math']:
   obj=o/(name+'-'+part+'.o');run([cc,*flags,*extra,'-c',o/(variant+'-'+part+'.c'),'-o',obj],name+'-'+part+'-build');objs.append(obj)
  exe=o/name;run([cc,*flags,*extra,*(['-DT56_BASELINE'] if variant=='baseline' else []),*(['-DT56_NO_PROVIDER'] if mode!='lease' else []),'-static',d/'contract.c',d/'support.c',d/'cases.c',r/'runtime/switch/source/lift_sync.c',*asm,*objs,'-Wl,--gc-sections','-Wl,--wrap=pthread_mutex_lock','-o',exe],name+'-link')
  for route in routes:run([*launch,exe,route],name+'-'+route)
  if mode=='lease':
   names=['strtol','strtoll','strtoull','_Stoul','_Stoull','_WStoul','strtod','wcstod','strtof']
   for route in routes:
    for entry in names:
     floating=entry in ['strtod','wcstod','strtof']
     if route=='math' and not floating:continue
     if variant=='candidate':
      for token in ['zero','max']:run([*launch,exe,route,entry,'valid','cross',token],name+'-'+route+'-'+entry+'-'+token,77)
      run([*launch,exe,route,entry,'valid','wrap'],name+'-'+route+'-'+entry+'-wrap')
     elif floating:run([*launch,exe,route,entry,'valid','wrap'],name+'-'+route+'-'+entry+'-wrap-fault',78)
 for route in routes:
  reference=(o/(arch+'-baseline-lease-'+route+'.log')).read_bytes()
  for mode in ['lease','cooperative','cpu-only']:assert reference==(o/(arch+'-candidate-'+mode+'-'+route+'.log')).read_bytes(),(arch,route,mode)
 print(arch,'BASELINE_TRACES_IDENTICAL',flush=True)
