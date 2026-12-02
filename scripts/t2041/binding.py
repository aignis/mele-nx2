"""Read-only F1a map binding, ELF/NRO coverage and independent global zero-hook gate."""
from pathlib import Path
import sys,json,hashlib,re,struct,subprocess

from elf import read
R=Path('/mnt/v/masseffect/me1-sw2');O=R/'out/t2033-f1';E=O/'isa-evidence-t2041'
def load(p):return json.loads(Path(p).read_text())
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def put(n,v):(E/n).write_text(json.dumps(v,indent=2)+'\n')
v=load(O/'verification.json');assert v['link']==v['check_nro']=='PASS'
for k,x in v['artifacts'].items():assert sha(O/k)==x['sha256']
b,secs,syms,ph=read(O/'F1-runtime-ME1-nx2.elf')
delta=load(E/'input-delta.json');ml=(O/'F1-runtime-ME1.map').read_text().splitlines();start=next(i for i,l in enumerate(ml) if 'Linker script and memory map' in l)
kept=[];dropped=[];section=''
for i,l in enumerate(ml):
 m=re.match(r'^ (\.[^\s]+)(?:\s|$)',l)
 if m:section=m[1]
 m=re.search(r'(0x[0-9a-f]+)\s+(0x[0-9a-f]+)\s+(.+?)\s*$',l)
 if m:(kept if i>=start else dropped).append((section,int(m[1],16),int(m[2],16),m[3]))
reports=[]
for u in delta['inputs']:
 if u.get('equal_F1a') is not False:continue
 assert u['path'].endswith('.o'),'Changed archive requires explicit member audit'
 ob,os,_,_=read(Path(u['path']));spans=[]
 for section,addr,size,owner in kept:
  if owner!=u['path'] or not size:continue
  s=os.get(section)
  if not s or not s[2]&4:continue
  assert size==s[5],(u['path'],section,size,s[5])
  assert any(p[0]==1 and p[1]&1 and p[3]<=addr and addr+size<=p[3]+p[5] for p in ph)
  spans.append(dict(section=section,address=hex(addr),bytes=size))
 allx={n for n,s in os.items() if s[2]&4 and s[5]};kx={x['section'] for x in spans};dx={n for n,addr,size,owner in dropped if owner==u['path'] and size}
 assert allx<=kx|dx,(u['path'],allx-kx-dx)
 reports.append(dict(path=u['path'],sha256=u['sha256'],linked_spans=spans,discarded=sorted(allx-kx),all_executable_input_sections_accounted=True))
assert len(reports)==delta['changed_direct_inputs']
put('changed-input-binding.json',reports)
exec((Path(__file__).parent/'binding_tail.py').read_text())
# Reuse E2's independent complete zero-hook gate, tied to the definitive ELF hash.
z=load(O/'global-call-gate.json');assert z['pf_bridge_calls']==0 and z['pass_zero_calls'] and z['sha256']==v['artifacts']['F1-runtime-ME1-nx2.elf']['sha256']
put('global-zero-calls-reused.json',dict(status='PASS',gate_sha256=sha(O/'global-call-gate.json'),gate=z,source='out/t2033-f1/global-call-gate.json',reexecuted=False))
# Compare every guest entry and size, not only the names; reject mapping outside executable segments.
_,_,parent_syms,_=read(R/'out/t1992-f1a/F1a-quota-no-profiler-ME1-nx2.elf')
old={k:v for k,v in parent_syms.items() if k.startswith('_fn_0x')};new={k:v for k,v in syms.items() if k.startswith('_fn_0x')}
assert old.keys()==new.keys() and len(new)==75320
entries=[]
for name,(_,_,idx,addr,size) in new.items():
 assert size==old[name][4],name
 assert addr%4==0 and any(p[0]==1 and p[1]&1 and p[3]<=addr and addr+max(size,4)<=p[3]+p[5] for p in ph),name
 entries.append(dict(name=name,address=hex(addr),bytes=size,baseline_address=hex(old[name][3])))
put('guest-symbol-coverage.json',dict(status='PASS',baseline='F1a/T1997',guest_symbols=len(new),exact_guest_symbol_name_and_size_set=True,all_entries_aligned_executable=True,entries=entries))
print('BINDING_AND_GUEST_PASS',len(reports),len(new),flush=True)
