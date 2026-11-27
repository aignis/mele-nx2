from pathlib import Path
import subprocess,sys
r=Path(__file__).resolve().parents[2];o=Path(sys.argv[1]);o.mkdir(parents=True,exist_ok=True)
s=r/'runtime/switch/source'
c=['gcc','-O2','-std=c11','-Wall','-Wextra','-Werror','-D__SWITCH__','-I'+str(s),str(s/'ouncevk_channel_tap.c'),str(r/'tests/t663/channel.c'),'-Wl,--wrap=nvIoctl,--wrap=nvIoctl2','-o',str(o/'channel')]
subprocess.run(c,check=True)
for mode in range(7):
 p=subprocess.run([str(o/'channel'),str(mode)],capture_output=True,text=True);(o/f'mode{mode}.log').write_text(p.stdout+p.stderr);assert p.returncode==0,(mode,p.stderr);print(p.stdout.splitlines()[0])
