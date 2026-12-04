"""Generate hooks against the exact T3074 selected fast bridge, preserving macros."""
from pathlib import Path
import subprocess,hashlib,json
R=Path('/mnt/v/masseffect/me1-sw2');O=R/'out/t3081';O.mkdir(exist_ok=True)
commit='59e6f0534bb8a217da39e127a8b58a2824a3471d';rel='runtime/switch/source/sw_trampoline.S'
b=subprocess.check_output(['git','--git-dir='+str(R/'.git'),'show',commit+':'+rel]);s=b.decode()
assert hashlib.sha256(b).hexdigest()=='2ed4847b524d63ddb0bc8bfa0d70b365b691f0c359d363d21c660b1ed4f26e70'
# x29 holds the import site with guard bit. All guest SIMD/GPR state has been saved.
# Retain the selected target across the provider call in an extra activation-local slot.
needle='    mov x0, x28\n    mov x1, x24\n    mov x2, x23\n    mov x3, x22\n    blr x16'
assert s.count(needle)==1
hook='''    sub sp,sp,#32
    str x16,[sp]
    and x0,x29,#0x7fffffffffffffff
    mov x1,x16
    mov w2,#1
    mov w3,#0
    mov x4,xzr
    bl t3081_event
    ldr x16,[sp]
    mov x0, x28
    mov x1, x24
    mov x2, x23
    mov x3, x22
    blr x16
    str x0,[sp,#8]
    and x0,x29,#0x7fffffffffffffff
    ldr x1,[sp]
    mov w2,#1
    mov w3,#1
    ldr x4,[sp,#8]
    bl t3081_event
    ldr x0,[sp,#8]
    add sp,sp,#32'''
s=s.replace(needle,hook)
needle='    bl host_shim_hit\n    HLE_RETURN';assert s.count(needle)==1
s=s.replace(needle,'''    mov w3,#0
    mov x4,xzr
    bl t3081_generic_event
    ldr x0,[sp,#736]
    ldr x1,[sp,#744]
    mov x2,sp
    bl host_shim_hit
    ldr x0,[sp,#736]
    ldr x1,[sp,#744]
    mov x2,sp
    mov w3,#1
    ldr x4,[sp,#HLE_CALL_RET]
    bl t3081_generic_event
    HLE_RETURN''')
(O/'sw_trampoline.S').write_text(s)
(O/'transform.json').write_text(json.dumps(dict(source_commit=commit,path=rel,source_sha256=hashlib.sha256(b).hexdigest(),output_sha256=hashlib.sha256(s.encode()).hexdigest(),limits=['Prototype only. Needs ABI and counter-conservation gate, window control/readout, native object receipt, relink, and measured overhead before use.']),indent=2))
