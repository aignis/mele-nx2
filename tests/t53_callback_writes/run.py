from pathlib import Path
import subprocess,json,sys,resource,importlib.util
r=Path(__file__).resolve().parents[2];d=r/'tests/t53_callback_writes';o=Path(sys.argv[1]);o.mkdir(parents=True,exist_ok=False);resource.setrlimit(resource.RLIMIT_CORE,(0,0))
spec=importlib.util.spec_from_file_location('t53_prepare',d/'prepare.py');p=importlib.util.module_from_spec(spec);spec.loader.exec_module(p);rows=[]
def run(cmd,label,expected=0):
 if cmd[0]=='qemu-aarch64-static':
  for proc in Path('/proc').iterdir():
   if proc.name.isdigit():
    try:first=(proc/'cmdline').read_bytes().split(b'\0')[0]
    except OSError:continue
    assert b'qemu-aarch64' not in first,'QEMU occupied'
 q=subprocess.run(list(map(str,cmd)),capture_output=True,text=True,timeout=60);(o/(label+'.log')).write_text(q.stdout+q.stderr);rows.append(dict(name=label,command=list(map(str,cmd)),rc=q.returncode,expected=expected));(o/'results.json').write_text(json.dumps(rows,indent=2)+'\n');print(label,q.returncode,flush=True);assert q.returncode==expected,(q.stdout+q.stderr)[-3000:]
for variant in ['candidate','baseline']:
 s=(r/'runtime/bare/libc_shims.c').read_text() if variant=='candidate' else subprocess.check_output(['git','-C',str(r),'show','4557129f:runtime/bare/libc_shims.c']).decode();(o/(variant+'.c')).write_text(p.generated(s))
(o/'stack-thunk.S').write_text(p.stack_thunk())
cases=['sort-swap','sort-gap','sort-wide','sort-many','sort-reentrant','sort-duplicates','sort-zero','sort-one','sort-size-zero','sort-missing','sort-invalid','sort-overflow','once-true','once-false','once-nonbool','once-low32-zero','once-high','once-reentrant','once-initialized','once-missing','once-invalid','once-retry','once-two']
for arch,cc,launch in [('host','gcc',[]),('aarch64','aarch64-linux-gnu-gcc',['qemu-aarch64-static','-cpu','max'])]:
 flags=['-O2','-g','-pthread','-fshort-wchar','-ffunction-sections','-fdata-sections','-DME1_HOST_BENCH','-DME1_SERVICE_TEST','-DME1_EXECUTE_ONCE_TEST','-DME1_QSORT_TEST','-DLIFT_SYNC_CHECKS','-DLIFT_GUEST_STORE_LEASE','-I'+str(r/'runtime/bare'),'-I'+str(r/'runtime/switch/source'),'-I/home/icasula/e1-t40-game/artifacts/out/codex-imports/final','-I'+str(d)]
 bridge=[r/'runtime/bare/guest_call.S',r/'runtime/bare/guest_context.c',r/'runtime/bare/guest_context.S',r/'runtime/switch/source/lift_guest_store.c',d/'guest.S',o/'stack-thunk.S'] if arch=='aarch64' else []
 for variant in ['candidate','baseline']:
  exe=o/(arch+'-'+variant);run([cc,*flags,*(['-DT53_BASELINE'] if variant=='baseline' else []),'-static',d/'contract.c',d/'cases.c',d/'support.c',o/(variant+'.c'),r/'runtime/switch/source/lift_sync.c',*bridge,'-Wl,--gc-sections','-Wl,--wrap=pthread_mutex_lock','-o',exe],arch+'-'+variant+'-build')
  for case in cases:run([*launch,exe,case],arch+'-'+variant+'-'+case)
  run([*launch,exe,'once-dma-claim'],arch+'-'+variant+'-once-dma-claim',42 if variant=='baseline' else 0)
  if variant=='candidate':
   for case,phases in [('sort-swap',[1]),('once-true',[1,2]),('once-false',[1,2])]:
    for phase in phases:
     for token in ['zero','max']:run([*launch,exe,case,str(phase),token],arch+'-'+case+'-'+str(phase)+'-'+token,77)
 for case in cases:assert (o/(arch+'-candidate-'+case+'.log')).read_bytes()==(o/(arch+'-baseline-'+case+'.log')).read_bytes(),(arch,case)
 print(arch,'BASELINE_TRACES_IDENTICAL',flush=True)
