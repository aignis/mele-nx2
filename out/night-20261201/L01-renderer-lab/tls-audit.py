from pathlib import Path
import struct,json,hashlib,mmap,subprocess,collections
R=Path('/mnt/v/masseffect/me1-sw2');O=R/'out/night-20261201/L01-renderer-lab';ar='/opt/devkitpro/devkitA64/bin/aarch64-none-elf-ar'
def sha(p):
 h=hashlib.sha256()
 with open(p,'rb') as f:
  for x in iter(lambda:f.read(1048576),b''):h.update(x)
 return h.hexdigest()
def parse(b):
 off=struct.unpack_from('<Q',b,40)[0];z,n,si=struct.unpack_from('<HHH',b,58);ss=[struct.unpack_from('<IIQQQQIIQQ',b,off+i*z) for i in range(n)];st=ss[si];names=b[st[4]:st[4]+st[5]];sn=[names[s[0]:names.index(0,s[0])].decode() for s in ss];tabs={};syms=[]
 for idx,s in enumerate(ss):
  if s[1] not in [2,11]:continue
  q=ss[s[6]];strings=b[q[4]:q[4]+q[5]];tab=[]
  for o in range(s[4],s[4]+s[5],s[9]):
   no,info,other,sec,val,size=struct.unpack_from('<IBBHQQ',b,o);v=dict(name=strings[no:strings.index(0,no)].decode(),info=info,other=other,section=sec,value=val,size=size);tab.append(v)
  tabs[idx]=tab
  if s[1]==2:syms=tab
 rel=[]
 for idx,s in enumerate(ss):
  if s[1]!=4:continue
  for o in range(s[4],s[4]+s[5],s[9]):
   at,info,addend=struct.unpack_from('<QQq',b,o);sym=tabs[s[6]][info>>32];rel.append(dict(section=sn[s[7]],section_index=s[7],offset=at,type=info&0xffffffff,symbol=sym,addend=addend))
 return dict(b=b,ss=ss,sn=sn,syms=syms,rel=rel)
def sec(e,n):return e['ss'][e['sn'].index(n)]
def chunk(e,n):s=sec(e,n);return e['b'][s[4]:s[4]+s[5]]
def vabytes(e,va,size):
 for s in e['ss']:
  if s[1]!=8 and s[3]<=va and va+size<=s[3]+s[5]:return e['b'][s[4]+va-s[3]:s[4]+va-s[3]+size]
 raise ValueError(hex(va))
def sym(e,n):return next(x for x in e['syms'] if x['name']==n and x['section'])
def relr(e):
 result=set();cursor=0
 for (x,) in struct.iter_unpack('<Q',chunk(e,'.relr.dyn')):
  if not x&1:result.add(x);cursor=x+8
  else:
   for bit in range(1,64):
    if x&(1<<bit):result.add(cursor+(bit-1)*8)
   cursor+=63*8
 return result
files=[R/'out/133-savedata-names-prepared/133-savedata-names-ME1-nx2.elf',O/'L01-renderer-lab-ME1-nx2.elf']
# Keep file descriptors alive while mapping.
fds=[p.open('rb') for p in files];es=[parse(mmap.mmap(f.fileno(),0,access=mmap.ACCESS_READ)) for f in fds]
a,b=es;sa,sb=[sec(e,'.tdata') for e in es];assert sa[5]==sb[5]==7560 and sa[8]==sb[8]==16
assert sec(a,'.tbss')[5]==sec(b,'.tbss')[5] and sec(a,'.tbss')[8]==sec(b,'.tbss')[8]
raws=[chunk(e,'.tdata') for e in es];diff=[i for i in range(sa[5]) if raws[0][i]!=raws[1][i]];assert diff==[7520,7521,7536,7537,7544,7545,7552,7553]
rels=[relr(e) for e in es];base_lib=R/'out/124-terminal-fixed/candidate-inputs/gpu/libshadps4_videocore_sw2.a';new_lib=Path('/tmp/me1-build/t1772-link/libshadps4_videocore_sw2.a');malloc=Path('/opt/devkitpro/libounce/lib/libounce.a')
def member(lib,n):return subprocess.check_output([ar,'p',str(lib),n])
objects={};wordrows=[]
byname=collections.defaultdict(list);byaddr=collections.defaultdict(list)
for sy in b['syms']:byname[sy['name']].append(sy)
for sy in a['syms']:
 if sy['info']&15!=6 and sy['size']:byaddr[sy['value']].append(sy)
for off,owner,provider in [(7520,'_ZN4T27214caller_contextE','src__video_core__renderer_vulkan__vk_master_semaphore.cpp.o'),(7536,'__mi_thread_locals','malloc.o'),(7544,'__mi_theap_cached','malloc.o'),(7552,'__mi_theap_default','malloc.o')]:
 vals=[struct.unpack_from('<Q',x,off)[0] for x in raws];tls=[sym(e,owner) for e in es];assert all(x['value']==off and x['size']==8 for x in tls)
 provs=[parse(member(lib,provider)) for lib in ([base_lib,new_lib] if off==7520 else [malloc,malloc])];rr=[]
 for e in provs:
  t=sym(e,owner);rs=[r for r in e['rel'] if r['section_index']==t['section'] and r['offset']==t['value']];assert len(rs)==1;rr.append(rs[0])
 assert [(x['type'],x['symbol']['name'],x['addend']) for x in rr[:1]]==[(x['type'],x['symbol']['name'],x['addend']) for x in rr[1:]]
 assert rr[0]['type']==257 # R_AARCH64_ABS64
 assert all(sec(e,'.tdata')[3]+off in r for e,r in zip(es,rels))
 if off==7520:
  # The object relocation references a mergeable string section plus addend.
  strings=[];source_strings=[]
  for e,v,pr,r in zip(es,vals,provs,rr):
   data=vabytes(e,v,128);strings.append(data[:data.index(0)+1]);s=pr['ss'][r['symbol']['section']];at=s[4]+r['symbol']['value']+r['addend'];data=pr['b'][at:at+128];source_strings.append(data[:data.index(0)+1])
  assert strings[0]==strings[1]==source_strings[0]==source_strings[1]
  target=dict(kind='mergeable string',bytes_hex=strings[0].hex(),text=strings[0][:-1].decode(),provider=provider,relocation_target_section=provs[0]['sn'][rr[0]['symbol']['section']])
 else:
  targetname=rr[0]['symbol']['name']
  if not targetname:
   # STT_SECTION relocation: recover the concrete object symbol in that section.
   matches=[x for x in provs[0]['syms'] if x['section']==rr[0]['symbol']['section'] and x['size'] and x['value']==rr[0]['symbol']['value']+rr[0]['addend']]
   assert len(matches)==1,matches
   targetname=matches[0]['name']
  targets=[sym(e,targetname) for e in es]
  assert all(t['value']==v for t,v in zip(targets,vals));assert targets[0]['size']==targets[1]['size']
  size=targets[0]['size'];contents=[vabytes(e,v,size) if e['ss'][t['section']][1]!=8 else bytes(size) for e,t,v in zip(es,targets,vals)]
  normalized=[bytearray(x) for x in contents];pointer_rows=[]
  offsets=[sorted(x-v for x in rel if v<=x<v+size) for rel,v in zip(rels,vals)];assert offsets[0]==offsets[1]
  for at in offsets[0]:
   ptrs=[struct.unpack_from('<Q',x,at)[0] for x in contents];candidates=[]
   for sy in byaddr.get(ptrs[0],a['syms']):
    if sy['info']&15==6 or not sy['size'] or not sy['value']<=ptrs[0]<sy['value']+sy['size']:continue
    matches=[z for z in byname[sy['name']] if z['size']==sy['size'] and ptrs[1]-z['value']==ptrs[0]-sy['value']]
    if matches:candidates.append((sy['size'],sy['name'],ptrs[0]-sy['value']))
   assert candidates,(targetname,at,ptrs)
   resolved=min(candidates);pointer_rows.append(dict(offset=at,symbol=resolved[1],symbol_offset=resolved[2],values=ptrs))
   for n in normalized:n[at:at+8]=bytes(8)
  assert normalized[0]==normalized[1]

  target=dict(symbol=targetname,provider='libounce.a(malloc.o)',size=size,initial_contents_sha256=[hashlib.sha256(x).hexdigest() for x in contents],normalized_nonpointer_contents_sha256=hashlib.sha256(normalized[0]).hexdigest(),internal_RELR_pointers=pointer_rows,target_sections=[e['sn'][t['section']] for e,t in zip(es,targets)])
 wordrows.append(dict(tdata_offset=off,changed_byte_offsets=[i for i in diff if off<=i<off+8],TLS_symbol=owner,provider=provider,base_value=hex(vals[0]),candidate_value=hex(vals[1]),TLS_symbol_layout=tls,object_relocations=rr,final_RELR_sites=[hex(sec(e,'.tdata')[3]+off) for e in es],loader_meaning='RELR adds the runtime module base to this pointer; same semantic target in each ELF',target=target))
print('FOUR_WORDS_PASS',len(wordrows),flush=True)
(O/'tls-words.json').write_text(json.dumps(wordrows,indent=2))
# Full linked TLS symbol multiset, including duplicated local guards/mapping symbols.
def tlsrows(e):return sorted((x['name'],x['info'],x['other'],e['sn'][x['section']],x['value'],x['size']) for x in e['syms'] if x['info']&15==6 and x['section'])
assert tlsrows(a)==tlsrows(b);print('TLS_SYMBOLS_PASS',len(tlsrows(a)))
# Audit TLS consumers in every changed renderer member; other objects are inherited by hash.
recipe=json.loads((O/'recipe-at-link.json').read_text());cons=[]
for obj in recipe['objects']:
 name=obj['member'];ps=[parse(member(lib,name)) for lib in [base_lib,new_lib]];sets=[];detailed=[]
 for e in ps:
  rows=[r for r in e['rel'] if r['symbol']['info']&15==6 or 512<=r['type']<=573];detailed.append(rows);sets.append(collections.Counter((r['type'],r['symbol']['name'],r['addend']) for r in rows))
 equal=sets[0]==sets[1];cons.append(dict(member=name,relocation_multiset_equal=equal,base=detailed[0],candidate=detailed[1]))
 print('TLS_CONSUMERS',name,equal,len(detailed[0]),len(detailed[1]))
(O/'tls-consumers.json').write_text(json.dumps(cons,indent=2))
delta=[]
for x in cons:
 counters=[collections.Counter((y['section'],y['type'],y['symbol']['name'],y['addend']) for y in x[k]) for k in ['base','candidate']]
 assert set(counters[0])==set(counters[1]),x['member']
 if counters[0]!=counters[1]:
  removed=counters[0]-counters[1];added=counters[1]-counters[0]
  assert not added and x['member']=='src__video_core__renderer_vulkan__vk_rasterizer.cpp.o'
  assert all(k[2]=='_ZN11Blackbox1167scratchE' and k[1] in [549,551] and k[0].startswith('.text._ZN11Blackbox1167Capture') and count==3 for k,count in removed.items()) and len(removed)==2
  delta.append(dict(member=x['member'],removed=[dict(section=k[0],relocation_type=k[1],symbol=k[2],addend=k[3],count=v) for k,v in removed.items()],added=[],interpretation='Three fewer duplicated TLSLE HI12/LO12 address pairs for the same scratch TLS slot, entirely inside Blackbox116::Capture. Remaining references keep identical type/symbol/addend. Capture adds an early Recording() guard before auto& d=scratch, as explicitly declared by the Blackbox variant. This is diagnostic control/code generation, not a TLS offset, initialization or provider change.',source_patch_sha256=sha(R/'out/night-20261201/renderer-lab/blackbox/blackbox.patch')))
assert len(delta)==1
assert sha(files[1])==json.loads((O/'verification.json').read_text())['artifacts']['elf_final']['sha256']
assert sha(malloc)==next(x['sha256'] for x in json.loads((O/'frozen-inputs.json').read_text()) if x['path']==str(malloc))

report=dict(task='T1779',status='PASS_STATIC_TLS_EQUIVALENCE',ELFs=[dict(path=str(p.relative_to(R)),sha256=sha(p)) for p in files],tdata=dict(size=7560,alignment=16,base_address=sa[3],candidate_address=sb[3],changed_bytes=len(diff),changed_byte_offsets=diff,all_differences_resolved=wordrows),tbss=dict(base=sec(a,'.tbss'),candidate=sec(b,'.tbss'),zero_initialized=True),TLS_symbols=dict(multiset_equal=True,count=len(tlsrows(a)),rows=tlsrows(a)),consumer_evidence='out/night-20261201/L01-renderer-lab/tls-consumers.json',consumers_changed_members_TLS_target_sets_equal=True,consumer_relocation_count_delta=delta,provider_archive_sha256=sha(malloc),unchanged_inputs='frozen-inputs.json and archive-members.json: all other runtime/corpus/library objects inherited by hash; lift_overlay.o has no TLS sections',scope='Static TLS layout, initialization and addressing consumers; no physical startup or renderer transition equivalence claimed',candidate_modified=False,banks_repeated=False,ftp=False)
(O/'tls-equivalence.json').write_text(json.dumps(report,indent=2));print('PASS_STATIC_TLS_EQUIVALENCE')
