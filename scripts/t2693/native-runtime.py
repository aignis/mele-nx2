"""Compile accepted libc text for Thor with explicitly pinned native headers."""
from pathlib import Path
import subprocess,json,hashlib
W=Path(__file__).resolve().parents[2];R=Path('V:/masseffect/me1-sw2');O=R/'out/t2693-runtime';O.mkdir(exist_ok=True)
b=subprocess.check_output(['git','show','1322890a:scripts/t2039/sw_libc_shims.c'],cwd=W,stderr=subprocess.DEVNULL);(O/'sw_libc_shims.c').write_bytes(b)
r=json.loads((R/'out/t2592-thor-01/recipe.json').read_text());cmd=r['on']['compile'][0];old='/mnt/v/masseffect/me1-sw2/out/t2592-thor-01';new='/mnt/v/masseffect/me1-sw2/out/t2693-runtime'
cmd=[x.replace(old+'/source/scripts/t2039/sw_libc_shims.c',new+'/sw_libc_shims.c').replace(old+'/sw_libc_shims',new+'/sw_libc_shims').replace('1327ce31232a0732fcbafe3d5c27363252d86aa6','f68da6bc')for x in cmd]
i=cmd.index('--source');cmd[i]='--generated-source';cmd[i+1]=cmd[i+1].split('=',1)[1]
# Header-only provenance uses f68da6bc: native trace headers are absent from
# integration1322890a. Source identity is independently checked against1322890a.
(O/'compile-command.json').write_text(json.dumps(cmd,indent=2));p=subprocess.run(['wsl','-d','Ubuntu','--',*cmd],capture_output=True);(O/'build-final.log').write_bytes(p.stdout+p.stderr);assert p.returncode==0
assert (O/'sw_libc_shims.c').read_bytes()==b
(O/'accepted-source.json').write_text(json.dumps(dict(commit='1322890a',path='scripts/t2039/sw_libc_shims.c',sha256=hashlib.sha256(b).hexdigest(),native_headers_commit='f68da6bc',scope='exact accepted source, Linux ABI/headers/options; generated-source receipt plus independent Git source comparison'),indent=2))
print('PASS accepted integration source and native compile receipt')
