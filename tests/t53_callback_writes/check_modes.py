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
 q=subprocess.run(list(map(str,cmd)),capture_output=True,text=True,timeout=60);(out/(label+'.log')).write_text(q.stdout+q.stderr);rows.append(dict(name=label,command=list(map(str,cmd)),rc=q.returncode));(out/'results.json').write_text(json.dumps(rows,indent=2)+'\n');print(label,q.returncode,flush=True);assert not q.returncode,(q.stdout+q.stderr)[-3000:]
cmd0=next(x['command'] for x in prior if x['name']=='aarch64-candidate-build');cases=[x['name'].removeprefix('aarch64-candidate-') for x in prior if x['name'].startswith('aarch64-candidate-') and x['name'] not in ['aarch64-candidate-build','aarch64-candidate-once-dma-claim']]
for mode in ['cooperative','cpu-only']:
 cmd=[x for x in cmd0 if mode!='cooperative' or x!='-DLIFT_GUEST_STORE_LEASE'];cmd.insert(1,'-DT53_BASELINE')
 if mode=='cpu-only':cmd.insert(1,'-DLIFT_GUEST_STORE_CPU_ONLY')
 exe=out/mode;cmd[cmd.index('-o')+1]=str(exe);run(cmd,mode+'-build')
 for case in cases:
  run(['qemu-aarch64-static','-cpu','max',exe,case],mode+'-'+case)
  assert (out/(mode+'-'+case+'.log')).read_bytes()==(unit/('aarch64-candidate-'+case+'.log')).read_bytes(),(mode,case)
 print(mode,'NATIVE_TRACES_IDENTICAL',flush=True)
