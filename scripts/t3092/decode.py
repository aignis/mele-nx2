"""Conservative bridge-only decoder. Never scans a stack for plausible imports."""
from collections import Counter
import json
from pathlib import Path
import re
import sys

def samples(path):
    row=None; stack=False
    for line in Path(path).open():
        if line.startswith('record '):
            if row is not None: yield row
            row={'regs':{},'stack':bytearray(),'period':0} if line.startswith('record sample:') else None
            stack=False
        if row is None: continue
        m=re.match(r'  ip (0x[0-9a-f]+)',line)
        if m: row['ip']=int(m[1],16)
        m=re.match(r'  period (\d+)',line)
        if m: row['period']=int(m[1])
        m=re.match(r'  user regs: abi=(\d+)',line)
        if m: row['abi']=int(m[1])
        m=re.match(r'    reg \((\w+)\) (0x[0-9a-f]+)',line)
        if m: row['regs'][m[1]]=int(m[2],16)
        m=re.match(r'  user stack: size (\d+) dyn_size (\d+)',line)
        if m: row['size'],row['dyn_size']=map(int,m.groups());stack=True
        elif stack and re.fullmatch(r'\s*(?:[0-9a-f]{16}\s*){1,4}',line):
            for word in line.split(): row['stack'].extend(int(word,16).to_bytes(8,'little'))
        elif stack: stack=False
    if row is not None: yield row

def decode(row,ranges,imports):
    pc=row['ip'];regs=row['regs'];carrier=None
    for r in ranges:
        if int(r['begin'],16)<=pc<int(r['end'],16): carrier=r;break
    if carrier is None: return None,'outside_verified_bridge'
    source=carrier['carrier']
    if source=='unknown': return None,'restored_identity'
    if row.get('abi')!=2: return None,'missing_register_abi'
    if source=='x1': site=regs.get('r1')
    elif source=='x29_low63':
        site=regs.get('r29');site=(site&0x7fffffffffffffff) if site is not None else None
    elif source=='stack_sp_plus':
        offset=carrier['offset'];data=row['stack']
        if row.get('dyn_size',0)<offset+8 or len(data)<offset+8: return None,'stack_truncated'
        site=int.from_bytes(data[offset:offset+8],'little')
    else: return None,'unsupported_carrier'
    if site not in imports: return None,'unmapped_site'
    return imports[site],source

if __name__=='__main__':
    rows=list(samples(sys.argv[1]));reasons=Counter()
    for r in rows:
        reasons['samples']+=1
        reasons['abi64']+=r.get('abi')==2
        reasons['registers33']+=len(r['regs'])==33
        reasons['stack1024_recovered']+=r.get('dyn_size')==1024 and len(r['stack'])==1024
    Path(sys.argv[2]).write_text(json.dumps(dict(reasons),indent=2)+'\n')
    print(json.dumps(dict(reasons)))
