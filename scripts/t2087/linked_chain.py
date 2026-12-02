"""Check resolved leaf code, including actual linked atomics/TLS callees."""
import hashlib
import json
from pathlib import Path
import subprocess
import sys
from audit_chain import parse,closure

binary=Path(sys.argv[1]);out=Path(sys.argv[2])
roots=['me1_gnm_packet_dispatch','lift_hle_try_enter_scalar','lift_hle_leave_scalar','_recomp_guest_context_v2']
known=roots+['me1_gnm_packet_dispatch.part.0','marker','__aarch64_ldadd4_relax','__aarch64_cas4_relax','__aarch64_read_tp']
functions={}
for name in known:
 text=subprocess.check_output(['aarch64-linux-gnu-objdump','-dr','--disassemble='+name,str(binary)],text=True)
 parsed=parse(text)
 if name in parsed:functions[name]=parsed[name]
report=dict(binary=str(binary),sha256=hashlib.sha256(binary.read_bytes()).hexdigest(),roots=[closure(functions,r) for r in roots],
            scope='Resolved linked scalar leaves and context accessor; unknown edges including veneers fail closed. FPCR/FPSR save/restore in the bridge is assessed by the ABI gate, not this scalar leaf gate.')
out.write_text(json.dumps(report,indent=2)+'\n')
for r in report['roots']:print(r['root'],r['status'],r['unresolved'])
assert all(r['status']=='PASS_SCALAR_CLOSED_CHAIN' for r in report['roots'])
