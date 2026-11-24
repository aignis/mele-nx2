from pathlib import Path
import tempfile
from independent_audit import audit
with tempfile.TemporaryDirectory() as folder:
    for operand,expected in [('[RBP]',True),('[RBP+8]',True),('[RBP-0x80]',True),('[EBP-4]',True),('[RAX+RBP]',False)]:
        file=Path(folder)/'fixture.s'
        file.write_text('_fn_0x10:\n // 0x10: MOV RAX, '+operand+'\n ldr x19, [x28, x16]\n')
        for cfg in [False,True]:
            result=audit(file,cfg)
            assert len(result['sites'])==1 and result['sites'][0]['rbp_base']==expected,(operand,cfg,result)
        print(operand,'PASS')
