from pathlib import Path
import re, subprocess
root=Path('/mnt/v/masseffect/me1-sw2/out/wt-e2-t7-fast-libc')
h=Path('/mnt/v/masseffect/me1-sw2/out/wt-e1-integrated-ui-movie')
m=h/'runtime/switch/build-runtime-lift-c42-toc-yield-integrated-ui-movie-gfx/runtime-lift-c42-toc-yield-integrated-ui-movie-gfx.map'
cpu=[x for x in re.findall(r'^LOAD (.+)$',m.read_text(),re.M) if re.search(r'code_\d+\.o$|guest_modules_synth.o$',x)]
assert len(cpu)==466
b='/tmp/e2-t7-host-build'
args=['make','-j4','all','BUILD='+b,'ARTIFACT_ROOT='+str(h),'CORPUS='+' '.join(cpu),'OODLE=1','HEAP=1','RENDER_STATS=1','IO_HLE=1','EXTRA_CFLAGS=-DLIFT_YIELD_QUOTA=4096']
r=subprocess.run(args,cwd=root/'runtime/host');raise SystemExit(r.returncode)
