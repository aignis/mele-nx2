from pathlib import Path
import struct,json,hashlib,subprocess
R=Path('/mnt/v/masseffect/me1-sw2');O=R/'out/night-20261201/I01-dispatch-control';E=O/'isa-evidence-t1797'
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def put(n,v):(E/n).write_text(json.dumps(v,indent=2))
v=json.loads((O/'verification.json').read_text());pf=json.loads((O/'preflight.json').read_text());rec=json.loads((R/'out/night-20261201/indirect-hash/compose-recipe.json').read_text())
ns={};exec((R/'out/139-no-stack-dmb/startup-dossier-t1750.py').read_text().split("base=R/'133-savedata")[0],ns);read=ns['read']
b,secs,syms,ph=read(R/v['artifacts']['elf_final']['path']);obj=Path(pf['substitution'][0]['after']['path']);ob,osecs,osyms,_=read(obj)
assert sha(obj)==rec['object_sha256']==json.loads((O/'producer/compile-receipt.json').read_text())['object']['sha256']
for row in json.loads((O/'frozen-inputs.json').read_text())+json.loads((O/'crt-inputs.json').read_text())+pf['reusable_evidence']+pf['tool_identities']:
 assert sha(row['path'])==row['sha256'],row['path']
loads=[line.strip() for line in (R/v['artifacts']['map']['path']).read_text().splitlines() if line.startswith('LOAD ')]
assert loads==json.loads((O/'expected-loads.json').read_text()) and len(loads)==554
# Verify every selected input against the accredited 133 manifest, excluding dispatcher only.
m=json.loads(Path(pf['base_manifest']['path']).read_text());frozen=json.loads((O/'frozen-inputs.json').read_text());assert len(frozen)==546
for a,z in zip(frozen[:532],m['corpus_objects_466']+m['runtime_objects_66']):assert a['sha256']==z['sha256']
put('input-preservation.json',dict(status='PASS',base='133',unchanged_inputs=545,LOAD_count=554,dispatcher_sha256=sha(obj),all_DMB_preserved_by_exact_corpus_hash=True))
def filepos(va):
 for s in secs.values():
  if s[1]!=8 and s[3]<=va<s[3]+s[5]:return s[4]+va-s[3]
 raise ValueError(hex(va))
# NRO text/RO/data match ELF PT_LOAD; header is generated, trailing segment alignment must be zero.
n=(R/v['artifacts']['nro']['path']).read_bytes();segments=[]
for i,p in enumerate([p for p in ph if p[0]==1]):
 off,size=struct.unpack_from('<II',n,0x20+i*8);assert off==p[3] and size>=p[5]
 skip=128 if i==0 else 0
 assert n[off+skip:off+p[5]]==b[p[2]+skip:p[2]+p[5]]
 assert not any(n[off+p[5]:off+size])
 segments.append(dict(offset=off,bytes=size,elf_bytes=p[5],header_skip=skip,padding_zero=True))
assert len(segments)==3
put('nro-elf-binding.json',dict(status='PASS',segments=segments,excluded='First 128 bytes are generated NRO header; all remaining mapped bytes verified'))
# All executable PT_LOAD bytes covered by executable sections or audited zero/NOP padding.
coverage=[]
for p in ph:
 if p[0]!=1 or not p[1]&1:continue
 spans=sorted((s[3],s[5],name) for name,s in secs.items() if s[2]&4 and s[5]);cursor=p[3];pad=0
 for va,size,name in spans:
  assert va>=cursor and va+size<=p[3]+p[5]
  gap=b[p[2]+cursor-p[3]:p[2]+va-p[3]];assert len(gap)%4==0 and all(w[0] in (0,0xd503201f) for w in struct.iter_unpack('<I',gap));pad+=len(gap);cursor=va+size
 gap=b[p[2]+cursor-p[3]:p[2]+p[5]];assert len(gap)%4==0 and all(w[0] in (0,0xd503201f) for w in struct.iter_unpack('<I',gap));pad+=len(gap)
 coverage.append(dict(address=hex(p[3]),bytes=p[5],section_bytes=sum(s[1] for s in spans),padding_bytes=pad,sections=[s[2] for s in spans]))
put('segment-coverage.json',dict(status='PASS',executable_segments=coverage,all_executable_segments_covered=True))
# Apply exact AArch64 link relocations to standalone dispatcher instructions; compare every resulting byte.
off=struct.unpack_from('<Q',ob,40)[0];cnt=struct.unpack_from('<H',ob,60)[0];ss=[struct.unpack_from('<IIQQQQIIQQ',ob,off+64*i) for i in range(cnt)];rel=osecs['.rela.text.recomp_lookup_guest'];st=ss[rel[6]];strings=ss[st[6]];names=ob[strings[4]:strings[4]+strings[5]]
text=osecs['.text.recomp_lookup_guest'];patched=bytearray(ob[text[4]:text[4]+text[5]]);base=syms['recomp_lookup_guest'][3];rows=[]
for pos,info,addend in struct.iter_unpack('<QQq',ob[rel[4]:rel[4]+rel[5]]):
 no,_,_,idx,val,_=struct.unpack_from('<IBBHQQ',ob,st[4]+(info>>32)*24);name=names[no:names.index(0,no)].decode()
 if not name:
  secname=next(k for k,s in osecs.items() if s==ss[idx]);anchor={'.bss':'recomp_sample_enabled','.rodata':'recomp_dispatch_index'}[secname];target=syms[anchor][3]+val+addend;name=secname
 else:target=syms[name][3]+addend
 w=struct.unpack_from('<I',patched,pos)[0];kind=info&0xffffffff
 if kind==275:
  delta=(target>>12)-((base+pos)>>12);assert -(1<<20)<=delta<(1<<20);imm=delta&0x1fffff;w=(w&~0x60ffffe0)|((imm&3)<<29)|((imm>>2)<<5)
 elif kind==277:w=(w&~0x003ffc00)|((target&4095)<<10)
 elif kind==283:
  delta=target-(base+pos);assert delta%4==0 and -(1<<27)<=delta<(1<<27);w=(w&~0x03ffffff)|((delta>>2)&0x03ffffff)
 else:raise AssertionError(('unknown relocation',kind))
 struct.pack_into('<I',patched,pos,w);rows.append(dict(offset=pos,type=kind,symbol=name,target=hex(target)))
assert bytes(patched)==b[filepos(base):filepos(base)+len(patched)]
put('linked-dispatcher.json',dict(status='PASS',object_sha256=sha(obj),entry=hex(base),bytes=len(patched),relocations=rows))
# Exact 1MiB immutable hash index.
idx=osecs['.rodata'];addr=syms['recomp_dispatch_index'][3];assert ob[idx[4]:idx[4]+1048576]==b[filepos(addr):filepos(addr)+1048576]
# Independently re-evaluate all final rows from object relocation records.
rel=osecs['.rela.data.rel.ro'];base=syms['recomp_dispatch_rows'][3];count=0
for pos,info,addend in struct.iter_unpack('<QQq',ob[rel[4]:rel[4]+rel[5]]):
 assert info&0xffffffff==257;no=struct.unpack_from('<I',ob,st[4]+(info>>32)*24)[0];name=names[no:names.index(0,no)].decode();assert struct.unpack_from('<Q',b,filepos(base+pos))[0]==syms[name][3]+addend;count+=1
assert count==75320
put('linked-table-index.json',dict(status='PASS',row_relocations=count,index_bytes=1048576,index_sha256=hashlib.sha256(ob[idx[4]:idx[4]+1048576]).hexdigest()))
raw=(R/v['artifacts']['elf_raw']['path']).read_bytes();pns={};exec((O/'tools/patch_replay_libgcc.py').read_text().split("if __name__")[0],pns);assert pns['patch'](bytearray(raw))==b
put('libgcc-final.json',dict(status='PASS',exact_five_patch_output=True,archive_sha256=sha(R/'out/t1417-unwinder-nosve/libgcc.a')))
print('BINDING_RELOCATIONS_PROVIDERS_PASS')
