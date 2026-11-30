from pathlib import Path
import sys,re
R=Path(__file__).resolve().parents[3];sys.path.insert(0,str(R/'tests/t1205'))
from transform import transform,hook
for transfer,kind in [('b _recomp_indirect_jump',9),('b    _recomp_call_shim',2),('br x16',3),('blr x16',3),('b _unknown',3)]:
 text='_fn_0x100:\n    '+transfer+'\n';out,c=transform(text);assert hook(kind,0x100) in out
 assert re.sub(r'    // PF BEGIN\n.*?    // PF END\n','',out,flags=re.S)==text
print('PASS tail pending, import return, raw BR/BLR and external transfer negatives')
