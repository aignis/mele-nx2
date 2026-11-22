"""Compare the emitted-block results with E2's real x86 operands and integer oracle."""
from pathlib import Path
import sys

out=Path(sys.argv[1])
native={tuple(map(int,t[:3])):int(t[3],16) for line in (out/'native.txt').read_text().splitlines() if (t:=line.split())}
assert len(native)==24
rows=[]
for line in (out/'linux.txt').read_text().splitlines():
    t=line.split()
    if len(t)==5 and t[0].isdigit():rows.append((*map(int,t[:4]),int(t[4],16)))
assert len(rows)==56
for sign,mode,trial,align,value in rows:
    # MM7 memory uses the same x86 operand pair as MM0 memory; the YMM guard
    # wraps the register form. Those extra state checks are executed on ARM.
    reference_mode={3:1,4:0}.get(mode,mode)
    assert value==native[sign,reference_mode,trial],(sign,mode,trial,align)
assert 'MMX_LINUX_PASS cases=56 unaligned=16 guards_q16_q17_q18=8' in (out/'linux.txt').read_text()
bare=(out/'bare.txt').read_text();assert 'MMX_EMITTED_PASS' in bare and bare.count('PASS p')==7 and 'FAIL' not in bare
old=(out/'old-bare.txt').read_text();assert 'MMX_EMITTED_FAIL' in old and old.count('FAIL p')==7
print('MMX_REGRESSION_PASS emitted_bare=7 old_emitted_failures=7 linux_cases=56 x86_reference=24 unaligned_guest=16 vector_guards=8')
