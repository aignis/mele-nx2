from pathlib import Path
import subprocess,json,shutil,hashlib
R=Path(__file__).resolve().parents[2];O=R/'out/t1256';P=Path('/home/icasula/e2-t1214-profiler');E=P/'out/t1214';B=Path('/home/icasula/e2-t72-all-in-one/runtime/switch/source');S=R/'runtime/switch/source'
O.mkdir(parents=True,exist_ok=True)
commands=json.loads((E/'runtime-commands.json').read_text())
flags=commands['lift_threads.o'];flags=flags[:flags.index('-c')]
flags=[x for x in flags if x!='-MD']
if '-MF' in flags:
 i=flags.index('-MF');del flags[i:i+2]
original={'lift_threads.c':E/'overlay/lift_threads.c','lift_session.c':E/'overlay/lift_session.c','lift_overlay.c':B/'lift_overlay.c','lift_2c0.c':B/'lift_2c0.c'}
receipt={}
for mode in ['control','candidate']:
 d=O/mode;d.mkdir(exist_ok=True);src=d/'src';src.mkdir(exist_ok=True)
 for n,f in original.items():shutil.copy2(f if mode=='control' else S/n,src/n)
 if mode=='candidate':
  for n in ['lift_registered_cpu.c','lift_registered_cpu.h','lift_overlay.h','lift_2c0.h']:shutil.copy2(S/n,src/n)
 for f in src.glob('*.c'):
  cmd=flags+['-I'+str(src),'-I'+str(B),'-c',str(f),'-o',str(d/(f.stem+'.o'))]
  # Local quoted headers first; remaining headers are certified effective84 inputs.
  with (d/(f.stem+'.log')).open('w') as out:subprocess.run(cmd,cwd=P/'runtime/switch',check=True,stdout=out,stderr=out)
  receipt[mode+'/'+f.stem]={'command':cmd,'sha256':hashlib.sha256((d/(f.stem+'.o')).read_bytes()).hexdigest()}
(O/'commands.json').write_text(json.dumps(receipt,indent=2))
print('Switch objects PASS')
