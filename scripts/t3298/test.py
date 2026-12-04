from pathlib import Path
import subprocess,os,json
W=Path(__file__).resolve().parents[2];O=Path('/mnt/v/masseffect/me1-sw2/out/t3298/bank');O.mkdir(parents=True,exist_ok=True)
subprocess.run(['gcc','-std=c11','-D_GNU_SOURCE','-I'+str(W/'runtime/switch/source'),str(W/'scripts/t3298/bank.c'),str(W/'runtime/switch/source/lift_capture_exit.c'),'-o','/tmp/t3298-bank'],check=True)
for mode in ['ok','gpu','white','io']:
 subprocess.run(['/tmp/t3298-bank',mode],env=dict(os.environ,BANK_OUT='/dev/null' if mode=='io' else str(O)),check=True)
 print('PASS',mode)
r=json.loads((O/'scene.json').read_text());data=(O/'scene.ppm').read_bytes().split(b'\n',3)[3];h=14695981039346656037
for b in data:h=((h^b)*1099511628211)&((1<<64)-1)
assert r['hash']==f'{h:016x}' and data==bytes([30,20,10,255,255,255]);print('PASS decoded RGB and receipt hash')
