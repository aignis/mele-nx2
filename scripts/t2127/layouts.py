"""Compare inherited and replacement class layouts using T2106's actual flags."""
import json
from pathlib import Path
import subprocess

R = Path('/mnt/v/masseffect/me1-sw2')
O = R/'out/t2127-replay-abi'
O.mkdir(parents=True, exist_ok=True)
B = Path('/tmp/me1-build/t2127'); B.mkdir(parents=True, exist_ok=True)
source = B/'layouts.cpp'
source.write_text('#include "video_core/renderer_vulkan/vk_rasterizer.h"\n#include "video_core/amdgpu/liverpool.h"\nint sizes[]={sizeof(Vulkan::Rasterizer),sizeof(VideoCore::BufferCache),sizeof(VideoCore::TextureCache),sizeof(AmdGpu::Liverpool)};\n')
d = json.loads((R/'out/t2106-linux/result.json').read_text())
cmd = next(x['command'] for x in d['commands'] if x['name']=='liverpool-compile')
cmd = cmd[:cmd.index('-c')]+['-Xclang','-fdump-record-layouts','-fsyntax-only',str(source)]
result = {}
for mode in ('inherited', 'replacement'):
    cc = [x for x in cmd if mode != 'inherited' or not (x.startswith('-I/tmp/me1-build/t2099/') or x.startswith('-DME1_PC_') or x.startswith('-DT8'))]
    cache = B/(mode+'.txt')
    if not cache.exists():
        p = subprocess.run(cc, capture_output=True, text=True, cwd='/home/icasula/e3-t5-f952-20261123/build')
        assert p.returncode == 0, (mode, p.stderr[-2000:])
        cache.write_text(p.stdout+p.stderr)
    blocks = cache.read_text().split('*** Dumping AST Record Layout')
    selected = [s for s in blocks if len(s.splitlines()) > 1 and any(s.splitlines()[1].endswith(' '+name) for name in ('Vulkan::Rasterizer','VideoCore::BufferCache','VideoCore::TextureCache','AmdGpu::Liverpool'))]
    (O/(mode+'-layouts.txt')).write_text('\n'.join(selected))
    result[mode] = dict(command=cc, selected=len(selected), rc=0)
(O/'layouts.json').write_text(json.dumps(result, indent=2))
print({k:v['selected'] for k,v in result.items()})
