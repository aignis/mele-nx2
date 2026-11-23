from pathlib import Path
import hashlib, os, subprocess
from PIL import Image
root=Path(__file__).resolve().parents[1]; out=root/'out/e2-f952-p0'; exe=out/'p0.exe'; png=out/'p0.png'
for mode in ("positive", "comparator", "gpu"):
 env=os.environ.copy(); env.pop('E2_P0_NEGATIVE',None); env.pop('E2_P0_GPU_NEGATIVE',None)
 if mode == 'comparator': env['E2_P0_NEGATIVE']='1'
 if mode == 'gpu': env['E2_P0_GPU_NEGATIVE']='1'
 path=out/(mode+'-forbidden.png' if mode != 'positive' else 'p0.png')
 if mode != 'positive' and path.exists(): raise SystemExit('negative output already exists')
 proc=subprocess.run([str(exe),str(path)],env=env,capture_output=True,text=True,timeout=30)
 (out/(mode+'.log')).write_text(proc.stdout+proc.stderr,encoding='utf8')
 want=0 if mode == 'positive' else 4; message={'positive':'differences=0','comparator':'differences=1','gpu':'differences=8192'}[mode]
 if proc.returncode!=want or message not in proc.stdout or (mode != 'positive' and path.exists()): raise SystemExit(f'bad result mode={mode} exit={proc.returncode}')
 print(mode, 'exit',proc.returncode,message)
im=Image.open(png).convert('RGBA'); data=im.tobytes(); expected=bytes((255,0,0,255))*4096
if im.size!=(64,64) or data!=expected: raise SystemExit('PNG pixels mismatch')
print('PNG',hashlib.sha256(png.read_bytes()).hexdigest(),'pixels',len(data),'PASS')
