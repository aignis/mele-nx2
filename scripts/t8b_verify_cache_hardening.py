"""Run negative regressions against the actual generated cache headers."""
from pathlib import Path
import subprocess,json,sys,difflib
project=Path(__file__).resolve().parents[1]
root=Path(sys.argv[1]).resolve()
base=Path.home()/'e3-t8-videocore-20261123'
up=Path.home()/'e3-t5-f952-20261123/upstream'
def run(cmd,label):
 p=subprocess.run([str(x) for x in cmd],capture_output=True,text=True)
 (root/(label+'.log')).write_text(p.stdout+p.stderr)
 assert p.returncode==0,(label,p.stderr)
 print(p.stdout.strip())
run(['g++','-std=c++23','-O2','-I'+str(root/'include'), '-I'+str(up/'externals/xxhash'),project/'renderer/switch_videocore/tests/cache_io_negative.cpp','-o',root/'cache-negative'],'negative-compile')
run([root/'cache-negative',root/'negative-fixtures'],'cache-negative')
f=json.loads((base/'toolchain-flags.json').read_text())['flags']
f=[x.replace(str(base/'include'),str(root/'include')) for x in f if not x.startswith(('-mcpu=','-mtp=','-fPIE','-fmax-errors='))]
run(['g++',*f,project/'renderer/switch_videocore/tests/cache_serdes_negative.cpp','-Wl,--gc-sections','-o',root/'serdes-negative'],'serdes-negative-compile')
run([root/'serdes-negative'],'serdes-negative')
# Authoritative diff of hardened files; initial generator patch precedes hardening.
patch=[]
for rel in ['video_core/cache_storage.cpp','video_core/renderer_vulkan/vk_pipeline_cache.cpp','common/serdes.h']:
 generated=root/('src' if rel.endswith('.cpp') else 'include')/rel
 patch.extend(difflib.unified_diff((up/'src'/rel).read_text().splitlines(True),generated.read_text().splitlines(True),fromfile='a/src/'+rel,tofile='b/src/'+rel))
(root/'cache-hardened.patch').write_text(''.join(patch))

run(['g++','-std=c++23','-O2','-I'+str(root/'include'),'-I'+str(up/'externals/xxhash'),project/'renderer/switch_videocore/tests/cache_profile_negative.cpp','-o',root/'profile-negative'],'profile-negative-compile')
run([root/'profile-negative',root/'profile-fixtures-replay'],'profile-negative')
