from pathlib import Path
import hashlib, os, subprocess
from PIL import Image
root=Path(__file__).resolve().parents[1]; out=root/'out/e2-f952-p0'; exe=out/'p0.exe'; png=out/'p0.png'
for negative in (False,True):
 env=os.environ.copy(); env.pop('E2_P0_NEGATIVE',None)
 if negative: env['E2_P0_NEGATIVE']='1'
 path=out/('negative-forbidden.png' if negative else 'p0.png')
 if negative and path.exists(): raise SystemExit('negative output already exists')
 proc=subprocess.run([str(exe),str(path)],env=env,capture_output=True,text=True,timeout=30)
 (out/('negative.log' if negative else 'positive.log')).write_text(proc.stdout+proc.stderr,encoding='utf8')
 want=4 if negative else 0; message='differences=1' if negative else 'differences=0'
 if proc.returncode!=want or message not in proc.stdout or (negative and path.exists()): raise SystemExit(f'bad result negative={negative} exit={proc.returncode}')
 print('negative' if negative else 'positive', 'exit',proc.returncode,message)
im=Image.open(png).convert('RGBA'); data=im.tobytes(); expected=bytes((255,0,0,255))*4096
if im.size!=(64,64) or data!=expected: raise SystemExit('PNG pixels mismatch')
print('PNG',hashlib.sha256(png.read_bytes()).hexdigest(),'pixels',len(data),'PASS')
