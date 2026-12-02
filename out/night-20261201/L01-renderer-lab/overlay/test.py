from pathlib import Path
import subprocess,json,hashlib
out=Path('/mnt/v/masseffect/me1-sw2/out/night-20261201/L01-renderer-lab/overlay'); w=Path('/tmp/me1-build/t1772');w.mkdir(exist_ok=True,parents=True); rows=[]
for name,sources in [('test_overlay',['test_overlay.c','renderer_overlay.c','lift_overlay.c']),('test_missing',['test_missing.c','renderer_overlay.c'])]:
 cmd=['gcc','-std=gnu11','-Wall','-Wextra','-Werror','-fsanitize=address,undefined','-fno-omit-frame-pointer','-I'+str(out)]+[str(out/s) for s in sources]+['-o',str(w/name)]
 subprocess.run(cmd,check=True);z=subprocess.run([str(w/name)],capture_output=True,text=True);assert z.returncode==0,z.stdout+z.stderr;rows.append(dict(command=cmd,run=str(w/name),rc=z.returncode,stdout=z.stdout,stderr=z.stderr,sources={s:hashlib.sha256((out/s).read_bytes()).hexdigest() for s in sources}));print(z.stdout.strip())
(out/'tests.json').write_text(json.dumps(dict(status='PASS_HOST_ASAN_UBSAN',tests=rows,limits='Mock contract provider only; not E3 physical transitions'),indent=2))
