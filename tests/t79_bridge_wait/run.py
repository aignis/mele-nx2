from pathlib import Path
import subprocess,json,sys,hashlib
r=Path(__file__).resolve().parents[2];s=r/'runtime/switch/source';o=Path(sys.argv[1]);o.mkdir(exist_ok=False);rows=[]
for arch,cc,launch in [('host','gcc',[]),('aarch64','aarch64-linux-gnu-gcc',['qemu-aarch64-static','-cpu','max'])]:
 cmd=[cc,'-O2','-g','-pthread','-DLIFT_SYNC_CHECKS','-DLIFT_GENERATION_PAUSE','-I'+str(s),'-I'+str(r/'renderer/switch_videocore/abi'),r/'tests/t79_bridge_wait/contract.c',s/'lift_generation_pause.c',s/'lift_sync.c',*(['-static'] if launch else []),'-o',o/arch]
 for name,command in [(arch+'-build',cmd),(arch,[*launch,o/arch])]:
  if launch and name==arch:
   for p in Path('/proc').iterdir():
    if p.name.isdigit():
     try: first=(p/'cmdline').read_bytes().split(b'\0')[0]
     except OSError:continue
     assert b'qemu-aarch64' not in first,'QEMU occupied'
  p=subprocess.run(list(map(str,command)),cwd=o,capture_output=True,text=True,timeout=45);(o/(name+'.log')).write_text(p.stdout+p.stderr);print(name,p.returncode,p.stderr[-2000:],p.stdout,flush=True);rows.append(dict(name=name,command=list(map(str,command)),rc=p.returncode));(o/'results.json').write_text(json.dumps(rows,indent=2));assert not p.returncode
 data=(o/'final.bin').read_bytes();assert data==b'GPU!'+b'z'*60;(o/(arch+'-final.bin')).write_bytes(data)
