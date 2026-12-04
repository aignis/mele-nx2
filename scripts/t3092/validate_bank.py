from collections import Counter
import json
import hashlib
from pathlib import Path
import subprocess
import struct
import sys
from decode import samples,decode
from elf_ranges import derive

O=Path(sys.argv[1]);elf=O/'native-bank' if (O/'native-bank').exists() else O/'bank'
receipt=json.loads((O/'receipt.json').read_text())
def load_segments(path):
    data=path.read_bytes();hdr=struct.unpack_from('<16sHHIQQQIHHHHHH',data);out=[]
    for i in range(hdr[10]):
        s=struct.unpack_from('<IIQQQQQQ',data,hdr[5]+i*hdr[9])
        if s[0]==1:out.append(dict(vaddr=s[3],filesz=s[5],memsz=s[6],flags=s[1],sha256=hashlib.sha256(data[s[2]:s[2]+s[5]]).hexdigest()))
    return out
rebuilt=load_segments(O/'bank');native=load_segments(elf);assert rebuilt==native
(O/'load-equivalence.json').write_text(json.dumps(dict(status='PASS_IDENTICAL_PT_LOAD',segments=native,limits=['ELF nonloaded symbol metadata can differ on rebuild; validation uses preserved native-bank SHA.']),indent=2)+'\n')
ranges,dis=derive(elf,json.loads((O/'native-started.json').read_text())['sha256'])
(O/'shim.dis').write_text(dis)
cmd=['aarch64-linux-gnu-nm','-n',str(elf).replace('\\','/').replace('V:/','/mnt/v/')]
if sys.platform=='win32':cmd=['wsl','-d','Ubuntu','--',*cmd]
symbols={line.split()[-1]:int(line.split()[0],16) for line in subprocess.check_output(cmd,text=True).splitlines() if len(line.split())==3}
truth={'phase_a_before':0x1050,'phase_b':0x1060,'phase_a_after':0x1050}
seen=Counter();bridge=Counter();bad=[]
for row in samples(O/'raw.dump'):
    for label,site in truth.items():
        if symbols[label]<=row['ip']<symbols[label]+8:
            actual=row['regs']['r29']&0x7fffffffffffffff
            seen[label]+=1
            if actual!=site:bad.append(dict(label=label,expected=site,actual=actual))
    target,reason=decode(row,ranges['ranges'],{0x1050:'A',0x1060:'B',**{0x1000+i*16:'prelude'+str(i) for i in range(5)}})
    if target:
        bridge[reason]+=1
        if reason=='stack_sp_plus' and target!='A':bad.append(dict(reason='generic_frame_not_A',actual=target))
    elif any(int(r['begin'],16)<=row['ip']<int(r['end'],16) for r in ranges['ranges']):bridge['unknown:'+reason]+=1
status='PASS_NATIVE_REENTRY_SAMPLES' if all(seen[x]>=10 for x in truth) and not bad and bridge['stack_sp_plus']>0 else 'FAIL_NATIVE_REENTRY_SAMPLES'
result=dict(status=status,known_phase_samples=dict(seen),mismatches=bad,bridge_samples=dict(bridge),abi_log=(O/'native-complete.log').read_text(),limits=['Only verified shim intervals and fixture phase PCs are decoded. Arbitrary game callees stay unknown; no heuristic stack scanning.'])
(O/'validation.json').write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(result));assert status.startswith('PASS'),result
