"""Patch only Liverpool's include selection in a T2611/T2632-style JSON recipe.
Usage: patch_recipe.py INPUT_JSON OUTPUT_JSON
Run run.py first to materialize the hash-verified historical scanner at out/t2638.
Retain every other unit unchanged. Candidate layout headers remain first for their paths.
"""
from pathlib import Path
import json,sys,hashlib,copy
SCANNER=Path('/mnt/v/masseffect/me1-sw2/out/t2638/f4-include/t8_dirty_scanner.h')
HASH='366026fba75f05928fe0c0cc51d2d8579ce27cc076e240468c1c9f269be1affa'
def patch(recipe):
 assert hashlib.sha256(SCANNER.read_bytes()).hexdigest()==HASH
 result=copy.deepcopy(recipe);found=0
 for u in result['units']:
  if u['unit']!='src__video_core__amdgpu__liverpool.cpp.o':continue
  found+=1;cmd=u['command'];assert '-I'+str(SCANNER.parent)not in cmd,'Already patched'
  overlays={x[2:]for x in cmd if x.startswith('-I')and x.endswith('/header-overlay')};assert len(overlays)==1,overlays
  target=Path('/tmp/me1-build/t2638-corrected')/(str(recipe.get('task','candidate'))+'-'+recipe['source_commit'][:8]);target.mkdir(parents=True,exist_ok=True)
  cmd[cmd.index('-o')+1]=str(target/u['unit']);cmd[cmd.index('-MF')+1]=str(target/(u['unit']+'.d'))
  cmd.insert(1,'-I'+str(SCANNER.parent))
  cmd+=['-fmacro-prefix-map='+str(SCANNER.parent)+'=/home/icasula/e2-t72-all-in-one/out/t72/library/tree','-fmacro-prefix-map='+overlays.pop()+'=/mnt/v/masseffect/me1-sw2/out/t2181-f2/source/header-overlay']
 assert found==1
 result['T2638_correction']=dict(scanner=str(SCANNER),sha256=HASH,scope='Compile only the changed Liverpool unit; other entries are retained for context and must not be rerun into inherited outputs',reason='T2611/T2632 widened include precedence selected the T2093 scanner, unlike original F4 Liverpool. Preserve original mixed header selection without editing renderer logic.',validation='F4 control in out/t2638/receipt.json; candidate deltas still require their own gates.')
 return result
if __name__=='__main__':
 p=Path(sys.argv[1]);q=Path(sys.argv[2]);q.write_text(json.dumps(patch(json.loads(p.read_text())),indent=2)+'\n')
