"""Reject deliberate PC, write-log and quota defects using already-built reference harness."""
from pathlib import Path
import argparse,subprocess,json,resource,hashlib
resource.setrlimit(resource.RLIMIT_CORE,(0,0))
p=argparse.ArgumentParser();p.add_argument('--build',type=Path,required=True);p.add_argument('--out',type=Path,required=True);a=p.parse_args();a.out.mkdir(parents=True,exist_ok=True)
mutations={'resume_pc':'c->rip++;return 1;','guest_write':'uint8_t v=42;t2893_write(0x10000,&v,1);c->mem_base[0x10000]=v;return 1;','quota':'return q+1;'}
rows=[]
for name,body in mutations.items():
 src=a.out/(name+'.cpp');src.write_text('#include "contract.h"\nvoid reference_step(GuestContext*);\nextern "C" uint64_t candidate_budget(GuestContext*c,uint64_t q){if(!q)return 0;t2893_dispatch();reference_step(c);'+body+'}\n')
 elf=a.out/(name+'.elf');cmd=['g++','-std=c++17','-O2','-fno-strict-aliasing','-I'+str(a.build),str(a.build/'bank.cpp'),str(src),str(a.build/'reference.o'),'-o',str(elf)]
 subprocess.run(cmd,check=True);r=subprocess.run([str(elf)],capture_output=True,text=True);(a.out/(name+'.log')).write_text(r.stdout+r.stderr);assert r.returncode!=0 and 'Assertion' in r.stderr,(name,r.returncode)
 rows.append(dict(defect=name,returncode=r.returncode,source_sha256=hashlib.sha256(src.read_bytes()).hexdigest(),rejected=True))
(a.out/'negative-tests.json').write_text(json.dumps(rows,indent=2)+'\n');print(rows)
