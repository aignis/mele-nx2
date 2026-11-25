from pathlib import Path
import subprocess,json,sys,resource,importlib.util
r=Path(__file__).resolve().parents[2];d=r/'tests/t58_format_outputs';o=Path(sys.argv[1]);o.mkdir(parents=True,exist_ok=False);resource.setrlimit(resource.RLIMIT_CORE,(0,0))
spec=importlib.util.spec_from_file_location('t58_prepare',d/'prepare.py');p=importlib.util.module_from_spec(spec);spec.loader.exec_module(p);rows=[]
def run(cmd,label,expected=0):
 if cmd[0]=='qemu-aarch64-static':
  for proc in Path('/proc').iterdir():
   if proc.name.isdigit():
    try:first=(proc/'cmdline').read_bytes().split(b'\0')[0]
    except OSError:continue
    assert b'qemu-aarch64' not in first,'QEMU occupied'
 q=subprocess.run(list(map(str,cmd)),capture_output=True,text=True,timeout=180);(o/(label+'.log')).write_text(q.stdout+q.stderr);rows.append(dict(name=label,command=list(map(str,cmd)),rc=q.returncode,expected=expected));(o/'results.json').write_text(json.dumps(rows,indent=2)+'\n');print(label,q.returncode,flush=True);assert q.returncode==expected,(q.stdout+q.stderr)[-3500:]
base=subprocess.check_output(['git','-C',str(r),'show','535e552e:runtime/bare/libc_shims.c']).decode();patch=o/'baseline.sed';patch.write_bytes(subprocess.check_output(['git','-C',str(r),'show','535e552e:runtime/host/host_libc_patch.sed']))
(o/'baseline-libc.c').write_text(p.generate(base,patch));(o/'model-libc.c').write_text(p.generate(base,patch,True));(o/'candidate-libc.c').write_text(p.generate((r/'runtime/bare/libc_shims.c').read_text(),r/'runtime/host/host_libc_patch.sed'))
(o/'dispatch.c').write_text((r/'runtime/switch/source/lift_dispatch.c').read_text());(o/'fast.c').write_text(p.fast_source((r/'runtime/switch/source/lift_fast_libc.c').read_text()))
for arch,cc,launch in [('host','gcc',[]),('aarch64','aarch64-linux-gnu-gcc',['qemu-aarch64-static','-cpu','max'])]:
 flags=['-O2','-g','-pthread','-ffunction-sections','-fdata-sections','-fshort-wchar','-DME1_SERVICE_TEST','-DME1_HOST_BENCH','-DLIFT_SYNC_CHECKS','-DLIFT_VIDEOCORE','-DME1_HOST_VC_MOCK','-I'+str(r/'runtime/bare'),'-I'+str(r/'runtime/switch/source'),'-I/home/icasula/e1-t40-game/artifacts/out/codex-imports/final','-I'+str(d)]
 model=o/(arch+'-model.o');run([cc,*flags,'-DLIFT_GUEST_STORE_LEASE','-DLIFT_GUEST_STORE_CPU_ONLY',*p.model_flags(),'-c',o/'model-libc.c','-o',model],arch+'-model-build')
 for variant,mode in [('baseline','lease'),('candidate','lease'),('candidate','cooperative'),('candidate','cpu-only')]:
  name=arch+'-'+variant+'-'+mode;extra=[] if mode=='cooperative' else ['-DLIFT_GUEST_STORE_LEASE'];extra+=['-DLIFT_GUEST_STORE_CPU_ONLY'] if mode=='cpu-only' else [];objs=[]
  for part in ['libc','dispatch','fast']:
   obj=o/(name+'-'+part+'.o');run([cc,*flags,*extra,'-c',o/(variant+'-libc.c' if part=='libc' else part+'.c'),'-o',obj],name+'-'+part+'-build');objs.append(obj)
  exe=o/name;run([cc,*flags,*extra,*(['-DT58_BASELINE'] if variant=='baseline' else []),*(['-DT58_NO_PROVIDER'] if mode!='lease' else []),'-static',d/'contract.c',d/'support.c',d/'cases.c',r/'runtime/switch/source/lift_sync.c',*objs,model,'-Wl,--gc-sections','-Wl,--wrap=pthread_mutex_lock','-Wl,--wrap=malloc','-Wl,--wrap=realloc','-Wl,--wrap=free','-o',exe],name+'-link')
  for route in ['bare','outer']:run([*launch,exe,route],name+'-'+route)
  if variant=='candidate' and mode=='lease':
   for route in ['bare','outer']:
    for entry,case,phase in [('snprintf','gp',1),('vsnwprintf_s','gp',1),('vsnwprintf_s','gp',2),('vsnprintf','float',1),('vsnprintf','float',2),('vsnprintf','overflow-gp',1),('vsnprintf','overflow-gp',2),('vsnprintf','overflow-gp',3),('vsnwprintf_s','alias-va',1),('wprintf','gp',1)]:
     for token in ['zero','max']:run([*launch,exe,route,entry,case,token,phase],name+'-'+route+'-'+entry+'-'+case+'-'+str(phase)+'-'+token,77)
    for phase in [1,2]:run([*launch,exe,route,'vsnwprintf_s','long','alloc',phase],name+'-'+route+'-allocation-'+str(phase),77)
    for phase in [1,2]:run([*launch,exe,route,'vsnwprintf_s','gp','wait',phase],name+'-'+route+'-wait-'+str(phase))
 for route in ['bare','outer']:
  reference=(o/(arch+'-baseline-lease-'+route+'.log')).read_bytes()
  for mode in ['lease','cooperative','cpu-only']:assert reference==(o/(arch+'-candidate-'+mode+'-'+route+'.log')).read_bytes(),(arch,route,mode)
 print(arch,'BASELINE_TRACES_IDENTICAL',flush=True)
