from pathlib import Path
import subprocess,json,sys,resource
out=Path(sys.argv[1]);unit=Path(sys.argv[2]);out.mkdir(parents=True,exist_ok=False);resource.setrlimit(resource.RLIMIT_CORE,(0,0));prior=json.loads((unit/'results.json').read_text());rows=[]
def run(cmd,label):
 if cmd[0]=='qemu-aarch64-static':
  for p in Path('/proc').iterdir():
   if p.name.isdigit():
    try:first=(p/'cmdline').read_bytes().split(b'\0')[0]
    except OSError:continue
    assert b'qemu-aarch64' not in first,'QEMU occupied'
 q=subprocess.run(list(map(str,cmd)),capture_output=True,text=True,timeout=120);(out/(label+'.log')).write_text(q.stdout+q.stderr);rows.append(dict(name=label,command=list(map(str,cmd)),rc=q.returncode));(out/'results.json').write_text(json.dumps(rows,indent=2)+'\n');print(label,q.returncode,flush=True);assert not q.returncode,(q.stdout+q.stderr)[-3000:]
link0=next(x['command'] for x in prior if x['name']=='aarch64-candidate-link');cases=[x for x in prior if x['name'].startswith('aarch64-candidate-') and x['name']!='aarch64-candidate-link' and not x['name'].endswith('-build')]
for mode in ['cooperative','cpu-only']:
 objects={}
 for part in ['libc','heap']:
  cmd=next(x['command'] for x in prior if x['name']=='aarch64-candidate-'+part+'-build').copy()
  if mode=='cooperative':cmd.remove('-DLIFT_GUEST_STORE_LEASE')
  else:cmd.insert(1,'-DLIFT_GUEST_STORE_CPU_ONLY')
  old=cmd[cmd.index('-o')+1];obj=out/(mode+'-'+part+'.o');objects[old]=str(obj);cmd[cmd.index('-o')+1]=str(obj);run(cmd,mode+'-'+part+'-build')
 cmd=[objects.get(x,x) for x in link0]
 if mode=='cooperative':cmd.remove('-DLIFT_GUEST_STORE_LEASE')
 else:cmd.insert(1,'-DLIFT_GUEST_STORE_CPU_ONLY')
 exe=out/mode;cmd[cmd.index('-o')+1]=str(exe);run(cmd,mode+'-link')
 for row in cases:
  route,case=row['name'].removeprefix('aarch64-candidate-').split('-',1);label=mode+'-'+route+'-'+case;run(['qemu-aarch64-static','-cpu','max',exe,route,case],label)
  if case!='concurrent':
   current=[s for s in (out/(label+'.log')).read_text().splitlines() if s.startswith('T54_CASE ')];original=[s for s in (unit/(row['name']+'.log')).read_text().splitlines() if s.startswith('T54_CASE ')];assert current==original,(mode,route,case)
 print(mode,'NATIVE_TRACES_IDENTICAL',flush=True)
# Execute the optional diagnostic path under instrumentation, not merely compile it.
cmd=next(x['command'] for x in prior if x['name']=='aarch64-candidate-heap-build').copy();cmd.insert(1,'-DME1_HEAP_BAD_TRACE');old=cmd[cmd.index('-o')+1];obj=out/'trace-heap.o';cmd[cmd.index('-o')+1]=str(obj);run(cmd,'trace-heap-build')
cmd=[str(obj) if x==old else x for x in link0];exe=out/'trace';cmd[cmd.index('-o')+1]=str(exe);run(cmd,'trace-link')
for route in ['core','fast']:
 for case in ['bad-free','bad-realloc']:run(['qemu-aarch64-static','-cpu','max',exe,route,case],'trace-'+route+'-'+case)
