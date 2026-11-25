from pathlib import Path
import subprocess,json,sys,resource
r=Path(__file__).resolve().parents[2];d=r/'tests/t65_generation_pause';s=r/'runtime/switch/source';o=Path(sys.argv[1]);o.mkdir(parents=True,exist_ok=False);resource.setrlimit(resource.RLIMIT_CORE,(0,0));rows=[]
def run(cmd,name):
 if cmd[0]=='qemu-aarch64-static':
  for p in Path('/proc').iterdir():
   if p.name.isdigit():
    try:first=(p/'cmdline').read_bytes().split(b'\0')[0]
    except OSError:continue
    assert b'qemu-aarch64' not in first,'QEMU occupied'
 q=subprocess.run(list(map(str,cmd)),capture_output=True,text=True,timeout=120);(o/(name+'.log')).write_text(q.stdout+q.stderr);rows.append(dict(name=name,command=list(map(str,cmd)),rc=q.returncode));(o/'results.json').write_text(json.dumps(rows,indent=2)+'\n');print(name,q.returncode,flush=True);assert not q.returncode,q.stdout+q.stderr
for arch,cc,launch in [('host','gcc',[]),('aarch64','aarch64-linux-gnu-gcc',['qemu-aarch64-static','-cpu','max'])]:
 exe=o/arch;run([cc,'-O2','-g','-static','-pthread','-DLIFT_SYNC_CHECKS','-DLIFT_GENERATION_PAUSE','-I'+str(s),d/'contract.c',s/'lift_generation_pause.c',s/'lift_sync.c','-o',exe],arch+'-build');run([*launch,exe],arch)
