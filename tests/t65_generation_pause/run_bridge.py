from pathlib import Path
import subprocess,json,sys,resource
r=Path(__file__).resolve().parents[2];d=r/'tests/t65_generation_pause';s=r/'runtime/switch/source';out=Path(sys.argv[1]);out.mkdir(exist_ok=False);rows=[];resource.setrlimit(resource.RLIMIT_CORE,(0,0))
def run(cmd,name,expected=0):
 if cmd[0]=='qemu-aarch64-static':
  for process in Path('/proc').iterdir():
   if not process.name.isdigit():continue
   try:first=(process/'cmdline').read_bytes().split(b'\0')[0]
   except OSError:continue
   assert b'qemu-aarch64' not in first,'QEMU occupied'
 q=subprocess.run(list(map(str,cmd)),capture_output=True,text=True,timeout=30);(out/(name+'.log')).write_text(q.stdout+q.stderr);rows.append(dict(command=list(map(str,cmd)),name=name,rc=q.returncode,expected=expected));(out/'results.json').write_text(json.dumps(rows,indent=2)+'\n');print(name,q.returncode,flush=True);assert q.returncode==expected,q.stdout+q.stderr
flags=['-O2','-g','-pthread','-ffunction-sections','-fdata-sections','-DLIFT_GENERATION_PAUSE','-DLIFT_SYNC_CHECKS','-I'+str(s),'-I'+str(r/'renderer/switch_videocore/abi')]
for arch,cc,launch in [('host','gcc',[]),('aarch64','aarch64-linux-gnu-gcc',['qemu-aarch64-static','-cpu','max'])]:
 exe=out/arch;run([cc,*flags,*(['-static'] if launch else []),d/'bridge.c',s/'lift_generation_pause.c',s/'lift_sync.c',s/'lift_videocore_bridge.c','-Wl,--gc-sections','-o',exe],arch+'-build');run([*launch,exe],arch);run([*launch,exe,'invalid-idle'],arch+'-lock-negative',-6)
