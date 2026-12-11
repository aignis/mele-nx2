"""Exercise the saved-CFG CLI with default, explicit ordered and relaxed policies."""
from pathlib import Path
import subprocess,json,hashlib
O=Path('V:/masseffect/me1-sw2/out/t2348-memory-order');F=O/'selector';F.mkdir(exist_ok=True)
image=F/'image.bin';image.write_bytes(bytes(4096)+bytes.fromhex('8b078907f0ff078707c3'))
source=F/'code_000.s';source.write_text('.globl _fn_0x1000\n_fn_0x1000:\nL_fn_0x1000_loc_0x1000:\n    // 0x1000: MOV EAX, [RDI]\n    // 0x1002: MOV [RDI], EAX\n    // 0x1004: LOCK INC [RDI]\n    // 0x1007: XCHG [RDI], EAX\n    // 0x1009: RET\n')
outputs={}
for mode,args in [('default',[]),('on',['-tso=true']),('off',['-tso=false'])]:
 out=F/mode
 cmd=[str(O/'relift.exe'),*args,str(image),str(source),str(out)]
 p=subprocess.run(cmd,capture_output=True,text=True);assert p.returncode==0,(cmd,p.stdout,p.stderr)
 text=(out/'code_000.s').read_text();receipt=json.loads((out/'relift.json').read_text())
 assert receipt['tso']==(mode!='off')
 assert ('ldapr' in text)==(mode!='off')
 assert ('stlr ' in text)==(mode!='off')
 assert 'ldaddal' in text and 'swpal' in text
 outputs[mode]=dict(command=cmd,source_sha256=hashlib.sha256(text.encode()).hexdigest(),receipt=receipt)
assert outputs['default']['source_sha256']==outputs['on']['source_sha256']
assert outputs['off']['source_sha256']!=outputs['on']['source_sha256']
(O/'selector.json').write_text(json.dumps(dict(status='PASS_CLI_SELECTOR',outputs=outputs),indent=2)+'\n')
print('PASS_CLI_SELECTOR default equals explicit on; relaxed ordinary, unchanged LOCK/XCHG')
