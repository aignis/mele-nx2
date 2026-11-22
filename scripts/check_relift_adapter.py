"""Directed regression for saved shims and PS4Recomp's existing SSE4A decoder."""
import argparse,json,subprocess
from pathlib import Path
p=argparse.ArgumentParser();p.add_argument('--out',type=Path,required=True);p.add_argument('--fixed',type=Path,required=True);p.add_argument('--old-shims',type=Path,required=True);p.add_argument('--old-decoder',type=Path,required=True);a=p.parse_args();a.out.mkdir(parents=True,exist_ok=False)
image=bytearray(64);image[16:23]=bytes.fromhex('f20f78c00808c3');(a.out/'image.bin').write_bytes(image)
stub='''_fn_0x20:
    adrp x0, _shim_sceSslInit@PAGE
    add  x0, x0, _shim_sceSslInit@PAGEOFF
    movz x1, #0x20
    b    _recomp_call_shim
'''
source='''.section __TEXT,__recomp_guest,regular,pure_instructions
.globl _fn_0x10
_fn_0x10:
L_fn_0x10_loc_0x10:
    // 0x10: INSERTQ X0, X0, 0x8, 0x8
    // 0x16: RET
.globl _fn_0x20
'''+stub
(a.out/'code_001.s').write_text(source);records=[]
for name,exe in [('fixed',a.fixed),('old-shims',a.old_shims),('old-decoder',a.old_decoder)]:
 folder=a.out/name;r=subprocess.run([str(exe.resolve()),'--record-unsupported',str((a.out/'image.bin').resolve()),str((a.out/'code_001.s').resolve()),str(folder.resolve())],stdout=subprocess.PIPE,stderr=subprocess.STDOUT);(a.out/(name+'.txt')).write_bytes(r.stdout);assert r.returncode==0
 text=(folder/'code_001.s').read_text();shim=stub.strip() in text;decoded='_recomp_unsupported_instruction' not in text and 'bfi x17, x16, #8, #8' in text
 assert (shim and decoded)==(name=='fixed'),(name,shim,decoded)
 records.append({'name':name,'shim_preserved':shim,'existing_SSE4A_decoder_used':decoded,'expected_rejection':name!='fixed'})
(a.out/'results.json').write_text(json.dumps(records,indent=2)+'\n');print('ADAPTER_CONTROLS_PASS',records)
