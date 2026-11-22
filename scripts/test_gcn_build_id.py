"""Check the effective no-MSL / SPIRV-Cross build identity contract."""
from pathlib import Path
import subprocess,sys,tempfile
root=Path(__file__).resolve().parents[1]
script=root/'scripts/gcn_switch_build_id.py'
with tempfile.TemporaryDirectory() as d:
 cross=Path(d)/'cross';cross.mkdir();out=Path(d)
 (cross/'libspirv-cross.a').write_bytes(b'archive-v1');(cross/'spirv.hpp').write_bytes(b'header-v1')
 def get(name,msl):
  p=out/(name+'.h');args=[sys.executable,str(script),str(root),str(p)]
  if msl:args+=['--spirv-cross-dir',str(cross)]
  subprocess.run(args,check=True,stdout=subprocess.DEVNULL);return p.read_bytes()
 off=get('vk',False);on=get('msl',True)
 (cross/'libspirv-cross.a').write_bytes(b'archive-v2');archive=get('msl-archive',True)
 (cross/'spirv.hpp').write_bytes(b'header-v2');header=get('msl-header',True)
 assert len({off,on,archive,header})==4 and get('vk-after',False)==off
 print('PASS no-MSL stable; MSL mode, archive and header each change identity')
