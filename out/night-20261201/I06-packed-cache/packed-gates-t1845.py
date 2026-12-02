from pathlib import Path
import json,struct,hashlib,subprocess
R=Path('/mnt/v/masseffect/me1-sw2');O=Path(__file__).resolve().parent
rd=lambda p:json.loads(Path(p).read_text());sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
ns={};exec((R/'out/139-no-stack-dmb/startup-dossier-t1750.py').read_text().split("base=R/'133-savedata")[0],ns);read=ns['read']
v=rd(O/'verification.json');b,ss,sy,ph=read(R/v['artifacts']['elf_final']['path'])
p=sy['recomp_indirect_packed_cache'];old=sy['recomp_indirect_cache'];start=sy['_start']
assert p[0]&15==1 and p[1]&3==2 and p[4]==32768 and p[3]%64==0,p
assert start[0]>>4==1 and start[1]&3==2 and start[3]==0,start
load=lambda a:next(x for x in ph if x[0]==1 and x[3]<=a<x[3]+x[6])
seg=load(p[3]);assert seg==load(old[3]) and seg[1]==6 and load(p[3]+p[4]-1)==seg
assert ss['.bss'][1]==8 and ss['.bss'][8]>=64
rows=rd(O/'row-relocations.json')['rows'];base=sy['recomp_dispatch_rows'][3]
def at(a,n):
 for s in ss.values():
  if s[1]!=8 and s[3]<=a and a+n<=s[3]+s[5]:return b[s[4]+a-s[3]:s[4]+a-s[3]+n]
 raise ValueError(hex(a))
keys=[];rvas=[]
for off,name,add,dest in rows:
 key=struct.unpack('<Q',at(base+off-8,8))[0];rva=dest-start[3]
 assert 0<key<2**32 and 0<rva<2**32 and dest%4==0 and load(dest)[1]&1,(key,dest)
 keys.append(key);rvas.append(rva)
assert len(keys)==75320
rel=rd(O/'linked-quota-dispatch.json');payload=[x for x in rel['relocations'] if x['symbol']=='recomp_indirect_packed_cache'];assert len(payload)==8
# These are the only explicit payload references in the changed ASM; final code is exactly relocation replayed.
elf=R/v['artifacts']['elf_final']['path']
for name in ['_recomp_indirect_call','_recomp_indirect_jump','_start','main','__libnx_init','threadStart']:
 addr=sy[name][3];size=sy[name][4]
 if size==0:size=min([v[3]-addr for v in sy.values() if v[3]>addr]+[4096]);size=min(size,4096) # zero-size symbol: bounded excerpt only, no function completeness claim
 with (O/(name+'.dis')).open('w') as f:subprocess.run(['/usr/bin/llvm-objdump-19','-d','--start-address='+str(addr),'--stop-address='+str(addr+size),str(elf)],stdout=f,check=True)
ctors=rd(O/'startup-dossier.json')['initializers']['candidate'];count=sum(len(x) for k,x in ctors.items() if 'init_array' in k)
result=dict(status='BLOCKED_FINAL_LIFETIME_AND_MEMORY_ATTRIBUTE_GATES',elf_sha256=sha(elf),storage=dict(symbol=p,old_symbol=old,hidden=True,bytes=32768,alignment=64,bss=True,same_RW_PT_LOAD=True,program_header=seg),start_hidden_zero=True,rows=dict(count=len(keys),keys_min=min(keys),keys_max=max(keys),RVA_min=min(rvas),RVA_max=max(rvas),checked_as_full64_before_range_assert=True,executable_aligned_destinations=True,absolute_relocations=75320),ASM_reference_binding=dict(status='PASS_SELECTED_OBJECT_ONLY',payload_relocations=payload,all_changed_text_bytes_replayed=True,quota_TLS_relocations=8,accesses='Source and final changed object use X LDR/STR with index4095 scaled8; no payload reset in changed object'),constructors=dict(init_array_count=count,inventory=ctors,status='INVENTORIED_NOT_EXHAUSTIVELY_REACHABILITY_AUDITED'),blocked=[dict(gate='All130 constructors and loader before threadStart have no consumers; immutable rows/base/code lifetime; no live reset',reason='Complete transitive direct/indirect call and alias audit absent. Final init-array inventory and early-loader disassemblies do not establish non-consumption or absence of wide/aliased resets across all inherited providers.'),dict(gate='Normal coherent memory, no Device/DMA aliases',reason='ELF proves shared RW PT_LOAD/BSS only. Runtime mapping attributes/alias lifetime are not encoded by PT_LOAD flags; no trace or complete loader/mapping proof supplied.')],limits=['No physical memory/weak-order certification','No global PASS; PARTIAL_DIAGNOSTIC','No banks repeated, compiler, FTP, or new source changes','ISA and functional independent reviews pending'])
(O/'packed-final-gates.json').write_text(json.dumps(result,indent=2))
v['status']='BLOCKED_FINAL_PACKED_GATES';v['checks']['packed_final_gates']=result['status'];v['delivery_allowed']=False;v['blocked']=result['blocked'];v['packed_final_gates']=dict(path=str((O/'packed-final-gates.json').relative_to(R)),sha256=sha(O/'packed-final-gates.json'));v['limitations']=result['limits'];(O/'verification.json').write_text(json.dumps(v,indent=2))
s=rd(O/'startup-dossier.json');s['packed_final_gates']=result;s['status']='BLOCKED_FINAL_PACKED_GATES';(O/'startup-dossier.json').write_text(json.dumps(s,indent=2));v['startup_dossier_sha256']=sha(O/'startup-dossier.json');(O/'verification.json').write_text(json.dumps(v,indent=2));print(result['status'],'constructors',count,'NRO',v['artifacts']['nro']['sha256'])
