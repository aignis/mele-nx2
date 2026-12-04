"""Run under WSL, preserve small logs on V:, use only task-owned temp binaries."""
import json, pathlib, subprocess, hashlib
root=pathlib.Path(__file__).resolve().parents[2]
out=pathlib.Path('/mnt/v/masseffect/me1-sw2/out/t3015');out.mkdir(exist_ok=True)
temp=pathlib.Path('/tmp/me1-build/t3015');temp.mkdir(parents=True,exist_ok=True)
legacy=subprocess.check_output(['git','--git-dir=/mnt/v/masseffect/me1-sw2/.git','show','36c5517e:runtime/switch/source/lift_calibration.c'])
(temp/'legacy.c').write_bytes(legacy)
results={}
for variant in ['legacy','fixed']:
    source=temp/'legacy.c' if variant=='legacy' else root/'runtime/switch/source/lift_calibration.c'
    cmd=['cc','-std=gnu11','-Wall','-Wextra','-Werror','-Wno-misleading-indentation','-Wno-unused-function','-fsanitize=address,undefined','-g','-I'+str(root/'runtime/switch/source'),str(root/'tests/t3015/walk.c'),str(source),'-o',str(temp/variant)]
    if variant=='legacy':cmd.insert(1,'-DLEGACY=1')
    p=subprocess.run(cmd,text=True,capture_output=True)
    (out/(variant+'-build.log')).write_text(p.stdout+p.stderr);assert p.returncode==0,p.stderr
    p=subprocess.run([str(temp/variant)],text=True,capture_output=True)
    (out/(variant+'-test.log')).write_text(p.stdout+p.stderr);assert p.returncode==0,p.stderr
    results[variant]=dict(output=p.stdout,command=cmd,source_sha256=hashlib.sha256(source.read_bytes()).hexdigest())
    print(p.stdout,end='')
(out/'results.json').write_text(json.dumps(results,indent=2)+'\n')
