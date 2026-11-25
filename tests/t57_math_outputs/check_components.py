from pathlib import Path
import subprocess,json,sys,resource
r=Path(__file__).resolve().parents[2];out=Path(sys.argv[1]);out.mkdir(parents=True,exist_ok=False);resource.setrlimit(resource.RLIMIT_CORE,(0,0));rows=[]
def run(cmd,label):
 if cmd[0]=='qemu-aarch64-static':
  for proc in Path('/proc').iterdir():
   if proc.name.isdigit():
    try:first=(proc/'cmdline').read_bytes().split(b'\0')[0]
    except OSError:continue
    assert b'qemu-aarch64' not in first,'QEMU occupied'
 q=subprocess.run(list(map(str,cmd)),capture_output=True,text=True,timeout=120);(out/(label+'.log')).write_text(q.stdout+q.stderr);rows.append(dict(name=label,command=list(map(str,cmd)),rc=q.returncode));(out/'results.json').write_text(json.dumps(rows,indent=2)+'\n');print(label,q.returncode,flush=True);assert not q.returncode,(q.stdout+q.stderr)[-3000:]
for arch,cc,launch in [('host','gcc',[]),('aarch64','aarch64-linux-gnu-gcc',['qemu-aarch64-static','-cpu','max'])]:
 run([cc,'-O2','-g',r/'tests/hle/libm_test.c',r/'runtime/bare/libm_shims.c',*(['-static'] if arch=='aarch64' else []),'-lm','-o',out/(arch+'-libm')],arch+'-libm-build')
 run([*launch,out/(arch+'-libm')],arch+'-libm')
