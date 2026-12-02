"""Read-only F1a map binding, ELF/NRO coverage and independent global zero-hook gate."""
from pathlib import Path
import sys,json,hashlib,re,struct,subprocess
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'t1995'))
from elf import read
R=Path('/mnt/v/masseffect/me1-sw2');O=R/'out/t1992-f1a';E=O/'isa-evidence-t1995'
def load(p):return json.loads(Path(p).read_text())
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def put(n,v):(E/n).write_text(json.dumps(v,indent=2)+'\n')
v=load(O/'verification.json');assert v['link']==v['check_nro']=='PASS'
for k,x in v['artifacts'].items():assert sha(O/k)==x['sha256']
b,secs,syms,ph=read(O/'F1a-quota-no-profiler-ME1-nx2.elf')
delta=load(E/'input-delta.json');ml=(O/'F1a-quota-no-profiler-ME1.map').read_text().splitlines();start=next(i for i,l in enumerate(ml) if 'Linker script and memory map' in l)
kept=[];dropped=[];section=''
for i,l in enumerate(ml):
 m=re.match(r'^ (\.[^\s]+)(?:\s|$)',l)
 if m:section=m[1]
 m=re.search(r'(0x[0-9a-f]+)\s+(0x[0-9a-f]+)\s+(.+?)\s*$',l)
 if m:(kept if i>=start else dropped).append((section,int(m[1],16),int(m[2],16),m[3]))
reports=[]
for u in delta['inputs']:
 if u.get('equal_F0') is not False:continue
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
assert len(reports)==468
put('changed-input-binding.json',reports)
exec((Path(__file__).parent/'binding_tail.py').read_text())
cmd=['python3',str(R/'out/t1967/tools/verify_elf.py'),str(O/'F1a-quota-no-profiler-ME1-nx2.elf'),'--json',str(E/'global-zero-calls.json')]
if not (E/'global-zero-calls.json').exists() or load(E/'global-zero-calls.json')['sha256']!=v['artifacts']['F1a-quota-no-profiler-ME1-nx2.elf']['sha256']:
 with (E/'global-zero-calls.log').open('w') as f:subprocess.run(cmd,stdout=f,stderr=subprocess.STDOUT,check=True)
z=load(E/'global-zero-calls.json');assert z['pf_bridge_calls']==0 and z['pass_zero_calls']
# Verify integration by committed source content, not ancestry (E2 cherry-picked deltas).
runtime=R/'runtime/bare/guest_call.S';hook=load(R/'out/t1967/runtime-hook/receipt.json');integration=load(E/'committed-integration.json');assert integration['runtime_blob_sha256']==hook['sources'][0]['blob_sha256'] and not integration['pf_bridge_in_runtime_source']
idx=load(O/'link-index.json');corpus=load(R/'out/t1967/receipt.json');rows={x['object']:x['object_sha256'] for x in corpus['rows']}
for p,h in rows.items():assert idx['inputs'][p]==h and sha(p)==h
assert len(rows)==466 and idx['inputs'][str(R/'out/t1967/runtime-hook/bare_guest_call.o')]==hook['object']['sha256']
put('integration-gate.json',dict(status='PASS_CONTENT_AND_EFFECTIVE_LINK',corpus_objects=466,guest_entries=corpus['guest_symbols'],runtime_source_sha256=integration['runtime_blob_sha256'],integration_commit=integration['commit'],runtime_object_sha256=hook['object']['sha256'],global_zero_calls=z['pf_bridge_calls'],global_code_words=z['code_words_scanned'],note='Committed source integration additionally pinned by publication receipt; no ancestry claim'))
print('BINDING_AND_GLOBAL_ZERO_PASS',len(reports),flush=True)
