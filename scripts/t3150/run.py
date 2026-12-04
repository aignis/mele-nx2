from pathlib import Path
import subprocess,json,hashlib
W=Path(__file__).resolve().parents[2];R=Path('/mnt/v/masseffect/me1-sw2');O=R/'out/t3150';B=Path('/tmp/me1-build/t3150');O.mkdir(exist_ok=True);B.mkdir(parents=True,exist_ok=True)
b=json.loads((R/'out/t3089-bank/receipt.json').read_text());cmd=b['compile'].copy();cmd=[str(W/'scripts/t3103/fixture.cpp') if x.endswith('fixture.cpp') else '-I'+str(W/'renderer/base133/layers/01') if x.startswith('-I') else x for x in cmd];cmd[cmd.index('-o')+1]=str(B/'fixture.o');cmd.insert(cmd.index('-c'),'-I'+str(W/'renderer/base133/base'))
def run(cmd,name):
 p=subprocess.run(cmd,capture_output=True,text=True);(O/name).write_text(p.stdout+p.stderr);assert p.returncode==0,(name,p.stderr[-3000:])
cmd.insert(1,'-DT3150_COHERENT_BANK');run(cmd,'compile.log');cmd=b['link'].copy();cmd[2]=str(B/'fixture.o');cmd[cmd.index('-o')+1]=str(O/'fixture.elf');run(cmd,'link.log');run(b['qemu'][:5]+[str(O/'fixture.elf'),str(O/('waits-'+str(__import__('time').time_ns())+'.jsonl'))],'qemu.log');print((O/'qemu.log').read_text())

# Verify the endpoint contract used by the #834 reader; cadence/coverage remain its gates.
import re
rows=[]
for line in (O/'qemu.log').read_text().splitlines():
 if 'generation=' not in line:continue
 row={k:int(v) for k,v in re.findall(r'(generation|present_id|frames|state|F_ns)=(\d+)',line)};row['label']=line.split()[0];rows.append(row)
def eligible(a,b):return a['state']==b['state']==1 and a['generation']==b['generation'] and b['present_id']>a['present_id'] and b['present_id']-a['present_id']==b['frames']-a['frames']
by={x['label']:x for x in rows}
assert eligible(by['N'],by['order2'])
for a,b in [('unpublished-reject','N'),('order2','gap-reject'),('order2','new-generation-endpoint'),('new-generation-endpoint','loss-reject'),('loss-reject','loss-sticky-reject')]:assert not eligible(by[a],by[b]),(a,b)
(O/'pairs.json').write_text(json.dumps(rows,indent=2))
