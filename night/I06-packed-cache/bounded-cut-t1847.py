from pathlib import Path
import json,struct,hashlib,re,bisect,collections,shutil,array
R=Path('/mnt/v/masseffect/me1-sw2');O=R/'out/night-20261201/I06-packed-cache';E=O/'final-gate-evidence-t1846';rd=lambda p:json.loads(Path(p).read_text());sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
if not (E/'first-cut-evidence.json').exists():shutil.copy2(O/'final-gate-evidence.json',E/'first-cut-evidence.json')
v=rd(O/'verification.json');ns={};exec((R/'out/139-no-stack-dmb/startup-dossier-t1750.py').read_text().split("base=R/'133-savedata")[0],ns);b,secs,sy,ph=ns['read'](R/v['artifacts']['elf_final']['path']);p=sy['recomp_indirect_packed_cache'][3];pe=p+32768
inputs=rd(O/'frozen-inputs.json');crt=rd(O/'crt-inputs.json');names=[]
for row in inputs+crt:
 z=Path(row['path']);assert sha(z)==row['sha256']
 if b'recomp_indirect_packed_cache' in z.read_bytes():names.append(row)
assert len(inputs)==546 and len(crt)==5 and len(names)==1 and names[0]['sha256'].startswith('0133e821')
base=rd(O/'parent-effective-inputs.json');assert sum(a['sha256']==z['sha256'] for a,z in zip(inputs,base))==545
ov=[dict(name=n,address=hex(z[3]),bytes=z[4]) for n,z in sy.items() if z[4] and z[0]&15 in (1,2) and z[3]<pe and p<z[3]+z[4] and n!='recomp_indirect_packed_cache'];assert not ov,ov
q=rd(E/'loader-intervals.json');a,z=[int(x,16) for x in q['RELRO']['interval']];rows=sy['recomp_dispatch_rows'];assert a<=rows[3] and rows[3]+rows[4]<=z and z<=int(q['BSS_zero_interval'][0],16)
# Exact final-code direct page+low12 address construction for this interval; does not infer general alias safety.
hits=[]
def sx(x,n):return x-(1<<n) if x>>(n-1) else x
for sn,s in secs.items():
 if not s[2]&4:continue
 ws=array.array('I',b[s[4]:s[4]+s[5]])
 for i,w in enumerate(ws):
  if w&0x9f000000!=0x90000000:continue
  pc=s[3]+i*4;page=(pc&~4095)+(sx(((w>>29)&3)|(((w>>5)&0x7ffff)<<2),21)<<12)
  if not p&~4095<=page<pe:continue
  reg=w&31
  for j in range(i+1,min(i+5,len(ws))):
   x=ws[j]
   if x&0xffc00000==0x91000000 and (x>>5)&31==reg:
    addr=page+((x>>10)&4095)
    if p<=addr<pe:hits.append(dict(ADRP=hex(pc),ADD=hex(s[3]+j*4),address=hex(addr),register=x&31))
    break # first ADD consumes/rebases ADRP register; later ADDs cannot reuse original page
(E/'isolation.json').write_text(json.dumps(dict(unchanged_inputs=545,CRT_inputs=5,all_inputs_hash_checked=True,named_payload_references=names,symbol_overlaps=ov,direct_ADRP_ADD_payload_hits=hits,limits=['ADRP+ADD scan is direct address construction only, not a general alias proof','No post-initialization reset identifiable by payload symbol/relocation or these direct address constructions; unidentified indirect callbacks remain separate']),indent=2))
# Attribute unresolved sites to effective link-map input ranges, preserving unknowns.
mp=(R/v['artifacts']['map']['path']).read_text().split('Linker script and memory map',1)[1];spans=[]
for line in mp.splitlines():
 m=re.match(r'^\s+(0x[0-9a-f]+)\s+(0x[0-9a-f]+)\s+(.+?(?:\.o|\.a\([^)]*\)))\s*$',line)
 if m and int(m[2],16)>0:spans.append((int(m[1],16),int(m[1],16)+int(m[2],16),m[3]))
spans.sort();starts=[x[0] for x in spans];g=rd(E/'startup-callgraph.json');groups=collections.Counter();sites=[]
for x in g['unresolved_indirect']:
 pc=int(x['site'],16);k=bisect.bisect_right(starts,pc)-1;provider=spans[k][2] if k>=0 and pc<spans[k][1] else 'UNRESOLVED_MAP_PROVIDER'
 z=dict(x,provider=provider);sites.append(z);groups[provider]+=1
(E/'indirect-providers.json').write_text(json.dumps(dict(sites=sites,groups=groups,intermediaries=[dict(family='Vulkan DispatchLoaderDynamic/VMA',source='indirect API function pointers obtained by loader init; 1336 sites in two DispatchLoaderDynamic init functions alone',unresolved='Exact function pointer target sets not certified here'),dict(family='glslang virtual/callback traversals and allocator/format callbacks',unresolved='Object vtables/callback registration may mediate targets; provider identity alone does not close target set'),dict(family='libc init_array',resolved='All132 init roots explicitly enumerated; this does not resolve other libc/user callbacks')],scope='Conservative B/BL and veneer graph; BR/BLR sites retained, no safe-by-absence assumption'),indent=2))
d=rd(O/'final-gate-evidence.json');d['task']='T1847';d['supersedes_scope']='T1846 first cut retained; no global alias or arbitrary-corruption proof required';d['isolation']=rd(E/'isolation.json');d['memory']['RELRO_covers_dispatch_rows_and_ends_before_BSS']=True;d['memory']['Normal_cacheable_coherent']='Explicit inherited hbloader/Horizon contract, pending physical validation; not an ELF gate';d['memory']['identified_interval_uses']='Initial BSS memset and four ASM payload address constructions only. No identified payload interval use in GPU import/attribute calls; dynamic allocations are not treated as arbitrary aliases.';d['memory']['loader_interval_evidence']['platform_assumption']=d['memory']['Normal_cacheable_coherent'];d['startup']['unresolved_provider_counts']=groups;d['blocks']=['Startup target sets remain unresolved at enumerated BR/BLR sites in effective providers; no direct path to dispatcher is insufficient to exclude callback/vtable intermediary paths.','Post-BSS reset and attribute/GPU interval inventory is bounded to identified references; no identified payload reset or GPU/attribute interval use. This does not resolve indirect callback behavior.'];d['status']='BOUNDED_ISOLATION_AND_LOADER_CONTRACT_RECORDED_STARTUP_INDIRECTS_OPEN';d['evidence']={str(f.relative_to(R)):sha(f) for f in E.iterdir() if f.is_file()};(O/'final-gate-evidence.json').write_text(json.dumps(d,indent=2));print('BOUNDED_CUT',len(crt),'CRT',len(ov),'overlaps',len(hits),'direct payload constructions',groups.most_common(5))
