"""Re-use retained autonomous visual bank on immutable selected control sources."""
from pathlib import Path
import subprocess,tarfile,io,json,hashlib
R=Path('/mnt/v/masseffect/me1-sw2');O=R/'out/t3497';O.mkdir(exist_ok=True);B=Path('/tmp/me1-build/t3497');S=B/'source';S.mkdir(parents=True,exist_ok=True);G=['git','--git-dir='+str(R/'.git')];C='3e1a735c0907bc05d26fddff113fee4fc65f15db'
with tarfile.open(fileobj=io.BytesIO(subprocess.check_output(G+['archive',C,'runtime/switch/source','runtime/switch/profiler','renderer/base133/layers/01','scripts/t3261']))) as t:t.extractall(S,filter='data')
lib=B/'lib';lib.mkdir(exist_ok=True);target=lib/'libstdc++.so'
if not target.exists():target.symlink_to('/usr/aarch64-linux-gnu/lib/libstdc++.so.6')
driver=B/'qemu-cxx';driver.write_text('#!/bin/sh\nexec /usr/bin/clang++-19 --target=aarch64-linux-gnu -nostdinc++ -isystem /usr/include/c++/13 -isystem /usr/include/x86_64-linux-gnu/c++/13 -L/tmp/me1-build/t3497/lib "$@"\n');driver.chmod(0o755)
s=(R/'out/t3264/bank/bank-generator.py').read_text(encoding='utf-8-sig');s=s.replace("W=Path(__file__).resolve().parents[2]",'W=S').replace("out/t3264/bank","out/t3497/bank").replace('/tmp/me1-build/t3264','/tmp/me1-build/t3497').replace("refs/heads/e2/t3264-off-nro",C).replace("'t3264-'+version","'t3497-reference-'+version")
s=s.replace("(B/'fixture.c').write_text(fixture)", "fixture=fixture.replace('bank_draw(\"progress\",1);','{bank_draw(\"progress\",1);bank_draw(\"progress-hidden\",0);}')\n(B/'fixture.c').write_text(fixture)")
s=s.replace("['progress','saving'", "['progress','progress-hidden','saving'")
(O/'bank').mkdir(exist_ok=True);(O/'bank-generator.py').write_text(s);exec(compile(s,'T3497 existing selected OFF visual recipe','exec'),globals())
O=R/'out/t3497'
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
files=['runtime/switch/source/'+n+'.c' for n in ['lift_overlay','lift_session','lift_off_bench','lift_autobench','lift_capture_exit']]+['renderer/base133/layers/01/t8_fps_hud.h']
(O/'bank-sources.json').write_text(json.dumps([dict(path=p,commit=C,sha256=sha(S/p)) for p in files],indent=2))
with tarfile.open(O/'bank-sources.tar.gz','w:gz') as t:
 for p in [S,B/'facade.cpp',B/'visual.cpp',B/'fixture.c',B/'bank']:
  t.add(p,arcname=p.name)
print('PASS selected immutable source visual bank; final NRO binding pending')

