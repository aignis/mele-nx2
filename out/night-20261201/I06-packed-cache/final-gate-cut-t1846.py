from pathlib import Path
import json,struct,hashlib,bisect,collections,datetime
R=Path('/mnt/v/masseffect/me1-sw2');O=R/'out/night-20261201/I06-packed-cache';E=O/'final-gate-evidence-t1846';E.mkdir(exist_ok=True)
rd=lambda p:json.loads(Path(p).read_text());sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
v=rd(O/'verification.json');ns={};exec((R/'out/139-no-stack-dmb/startup-dossier-t1750.py').read_text().split("base=R/'133-savedata")[0],ns);b,secs,sy,ph=ns['read'](R/v['artifacts']['elf_final']['path'])
assert sha(R/v['artifacts']['elf_final']['path'])==v['artifacts']['elf_final']['sha256']
def at(a,n):
 for s in secs.values():
  if s[1]!=8 and s[3]<=a and a+n<=s[3]+s[5]:return b[s[4]+a-s[3]:s[4]+a-s[3]+n]
 return None
def sx(x,n):return x-(1<<n) if x>>(n-1) else x
funcs={}
for name,s in sy.items():
 if s[0]&15==2 or name in ['_start','__nx_dynamic','__nx_exit']:
  if s[3] not in funcs or s[4]>funcs[s[3]][1]:funcs[s[3]]=(name,s[4])
starts=sorted(funcs)
def owner(a):
 j=bisect.bisect_right(starts,a)-1
 return starts[j] if j>=0 else a
def fname(a):return funcs.get(owner(a),('UNKNOWN',0))[0]
def end(a):
 name,size=funcs[a];j=bisect.bisect_right(starts,a);return a+size if size else (starts[j] if j<len(starts) else a)
def veneer(a):
 z=at(a,16)
 if not z:return None
 ws=struct.unpack('<4I',z)
 # GNU AArch64 veneer: ADRP X16; ADD X16,X16,#lo12; BR X16.
 w,q,r=ws[:3]
 if w&0x9f00001f==0x90000010 and q&0xffc003ff==0x91000210 and r==0xd61f0200:
  imm=sx(((w>>29)&3)|(((w>>5)&0x7ffff)<<2),21);return (a&~4095)+(imm<<12)+((q>>10)&4095)
 # LDR X16 literal; BR X16, with absolute pointer literal.
 if w&0xff00001f==0x58000010 and q==0xd61f0200:
  ptr=at(a+sx((w>>5)&0x7ffff,19)*4,8)
  if ptr:return struct.unpack('<Q',ptr)[0]
 return None
arr=secs['.init_array'];roots=list(struct.unpack('<'+'Q'*(arr[5]//8),at(arr[3],arr[5])));assert len(roots)==132
rootrows=[dict(address=hex(a),symbol=fname(a)) for a in roots]
# Direct-call graph is conservative at function level. main is explicitly cut at first threadStart call.
main=sy['main'][3];cut=0xa27c8;stop=sy['threadStart'][3];dispatch={sy[n][3] for n in ['_recomp_indirect_call','_recomp_indirect_jump']}
cache={};unknown=[];calls=[]
def edges(a):
 if a in cache:return cache[a]
 targets=[];limit=end(a)
 if a==main:limit=min(limit,cut+4)
 # _start includes NRO header/mapping data until executable landing at0x80.
 begin=0x80 if a==0 else a
 for pc in range(begin,limit,4):
  raw=at(pc,4)
  if not raw:break
  w=struct.unpack('<I',raw)[0]
  if w&0x7c000000==0x14000000:
   t=pc+sx(w&0x3ffffff,26)*4
   if a<=t<limit:continue
   orig=t;resolved=veneer(t)
   if resolved is not None:t=resolved
   targets.append(t);calls.append(dict(owner=fname(a),site=hex(pc),kind='BL' if w>>31 else 'B',target=hex(t),symbol=fname(t),veneer=hex(orig) if orig!=t else None))
  elif w&0xfffffc1f in [0xd61f0000,0xd63f0000]:
   t=veneer(a) if pc<=a+8 else None
   if t is not None:targets.append(t)
   else:unknown.append(dict(owner=fname(a),entry=hex(a),site=hex(pc),kind='BLR' if w&0xfffffc1f==0xd63f0000 else 'BR',register=(w>>5)&31))
 cache[a]=targets;return targets
visited=set();parent={};queue=collections.deque(roots+[0,main]);rootset=set(roots+[0,main]);reached=[];boundaries=[]
while queue:
 raw=queue.popleft();a=raw if raw in funcs else owner(raw)
 if a in visited:continue
 visited.add(a)
 if a in dispatch:reached.append(a)
 if a==stop:boundaries.append(a);continue
 if a not in funcs:continue
 for t in edges(a):
  child=t if t in funcs else owner(t)
  if child not in parent and child not in rootset:parent[child]=a
  if child not in visited:queue.append(child)
def path(a):
 z=[a];seen={a}
 while a in parent and parent[a] not in seen:a=parent[a];seen.add(a);z.append(a)
 return [dict(address=hex(x),symbol=fname(x)) for x in reversed(z)]
(E/'startup-callgraph.json').write_text(json.dumps(dict(roots=rootrows,main_cut=hex(cut),visited_functions=len(visited),direct_edges=calls,unresolved_indirect=unknown,dispatch_paths=[path(a) for a in reached],threadStart_paths=[path(a) for a in boundaries],limits=['Function-level overapproximation, no branch feasibility claim','Unresolved indirect destinations are open; direct absence is not safety','main cut excludes instructions after its first threadStart; callees conservatively include full function','Zero-size symbols bounded by next function; _start skips header to0x80; no dynamic targets assumed']),indent=2))
# Inventory named references across all effective objects/archives, not arbitrary-corruption proof.
inputs=rd(O/'frozen-inputs.json');needle=b'recomp_indirect_packed_cache';named=[]
for row in inputs:
 p=Path(row['path']);data=p.read_bytes()
 if needle in data:named.append(dict(path=str(p),sha256=hashlib.sha256(data).hexdigest()))
(E/'payload-named-references.json').write_text(json.dumps(dict(references=named,scope='Symbol-name inventory all546 selected inputs, including archives. Alias/interval mapping calls examined separately; absence of name is not absence of pointer aliases.'),indent=2))
memnames=[n for n in sy if any(s in n for s in ['svcMapMemory','svcUnmapMemory','svcSetMemoryAttribute','svcSetMemoryPermission','svcMapPhysicalMemory','svcUnmapPhysicalMemory','svcMapSharedMemory','svcMapTransferMemory','svcMapIoRegion','__nx_dynamic'])]
memcalls=[x for x in calls if any(n==x['symbol'] for n in memnames)]
payload=rd(O/'packed-final-gates.json')['storage'];out=dict(task='T1846',status='FIRST_CUT_BLOCKED_WITH_CONCRETE_INDIRECT_AND_MAPPING_GAPS',utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),candidate_modified=False,artifact_hashes=v['artifacts'],verification_sha256=sha(O/'verification.json'),startup=dict(roots=132,named_CPP_constructors=130,visited_functions=len(visited),unresolved_indirect_count=len(unknown),dispatch_paths=[path(a) for a in reached],threadStart_paths=[path(a) for a in boundaries]),memory=dict(payload=payload,exact_interval=[hex(payload['symbol'][3]),hex(payload['symbol'][3]+32768)],named_references=named,mapping_symbols=memnames,effective_reachable_mapping_calls=memcalls,platform_assumption='PT_LOAD RW and BSS imply ordinary loader allocation under libnx/hbloader contract; physical attributes/aliases are not certified by ELF alone'),blocks=['Unresolved indirect callsites enumerated in startup-callgraph.json prevent exhaustive pre-threadStart non-consumer certification','Loader BSS initialization and mapping API argument/interval proof require final runtime/loader code analysis; present ELF permission proof does not certify physical Normal coherent attributes'],evidence={str(p.relative_to(R)):sha(p) for p in E.iterdir() if p.is_file()},limits=['Static first cut, no banks/FTP/recompile','Named-reference inventory is not an arbitrary-corruption requirement','Review and ISA pending; candidate remains blocked'])
(O/'final-gate-evidence.json').write_text(json.dumps(out,indent=2));print('FIRST_CUT',len(visited),'functions',len(unknown),'indirect',len(reached),'dispatch',len(named),'named inputs',len(memcalls),'mapping calls')
