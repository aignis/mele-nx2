"""Check previously failing locations and all known direct/relocated entries to SME helper."""
from pathlib import Path
import hashlib,json,sys,struct
W=Path(__file__).resolve().parents[2];R=Path('/mnt/v/masseffect/me1-sw2');O=R/'out/t3047';sys.path.insert(0,str(W/'scripts/t2041'));from elf import read
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
a=json.loads((O/'audit.json').read_text());assert a['status']=='PASS_FULL_ISA_ELF_NRO';b,ss,syms,ph=read(R/'out/t3044/masseffect-nx2.elf');old,oss,_,oph=read(R/'out/t3021/masseffect-nx2.elf')
def at(data,headers,addr,n):
 p=next(p for p in headers if p[0]==1 and p[3]<=addr and addr+n<=p[3]+p[5]);return data[p[2]+addr-p[3]:p[2]+addr-p[3]+n]
prior=json.loads((R/'out/t3041/delivery-gates.json').read_text());fixed=[]
for row in prior['isa']['unproved_sve']:
 addr=int(row['address'],16);assert struct.unpack('<I',at(old,oph,addr,4))[0]&0xffffffe0==0x04e0e3e0
 name=row['function'];fn=syms[name];words=struct.iter_unpack('<I',at(b,ph,fn[3],fn[4]));assert all(w&0xffffffe0!=0x04e0e3e0 for w, in words)
 fixed.append(dict(old_address=row['address'],function=name,new_function_address=hex(fn[3]),new_function_size=fn[4],CNTD_absent=True))
start=syms['__libgcc_arm_tpidr2_save'][3];end=start+syms['__libgcc_arm_tpidr2_save'][4];routes=a['scan']['helper_direct_routes'];outside=[r for r in routes if not start<=int(r['source'],16)<end];assert outside and all(int(r['target'],16)==start for r in outside),outside
relocations=[]
for n,s in ss.items():
 if s[1]!=4:continue
 for off in range(s[4],s[4]+s[5],s[9]):
  loc,info,addend=struct.unpack_from('<QQq',b,off)
  if start<=addend<end:
   assert addend==start,(n,hex(loc),hex(addend));relocations.append(dict(section=n,address=hex(loc),addend=hex(addend)))
# Exported symbols must not expose an alternate entry after the feature guard.
interior_symbols=[name for name,x in syms.items()if x[0]>>4 in (1,2) and start<x[3]<end];assert not interior_symbols,interior_symbols
# Every executable program segment must be covered by audited executable sections.
segments=[]
for p in ph:
 if p[0]!=1 or not p[1]&1:continue
 size=sum(s[5]for s in ss.values()if s[2]&4 and p[3]<=s[3] and s[3]+s[5]<=p[3]+p[5]);assert size==p[5];segments.append(dict(address=hex(p[3]),bytes=p[5],section_bytes=size))
r=dict(task='T3047',status='PASS_FULL_ISA_ELF_NRO_WITH_GUARDED_LIBGCC_EXCEPTION',NRO_sha256=a['nro_sha256'],ELF_sha256=a['elf_sha256'],auditor='out/t3047/audit.json',auditor_sha256=sha(O/'audit.json'),parameterization_sha256=sha(O/'parameterization.json'),coverage=dict(scanned_words=a['scan']['scanned_words'],executable_bytes=a['scan']['executable_bytes'],segments=segments,all_executable_segments_covered=True,loaded_sections_bound_to_NRO=len(a['all_loaded_bindings'])),five_fixed=fixed,helper=dict(guard=a['sme_guard_proofs'],direct_external_entries=outside,direct_internal_entries=[r for r in routes if start<=int(r['source'],16)<end],relocated_pointers=relocations,interior_exported_symbols=interior_symbols),exceptions=a['scan']['guarded'],prohibited=len(a['scan']['prohibited']),unknown=len(a['scan']['unknown']),unproved_sve=len(a['unproved_sve']),limits=['Static direct branches, relocated pointers and exported-symbol entry census; cannot prove arbitrary computed runtime jump targets.','Guarded libgcc SME body retained; no SVE instruction in replacement unwinder.','No physical boot or gameplay correctness; source-object provenance remains partial.'])
(O/'receipt.json').write_text(json.dumps(r,indent=2)+'\n');print(r['status']);print(r['NRO_sha256']);print('coverage',r['coverage'])
