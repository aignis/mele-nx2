"""Bind existing full ISA auditor and guard proofs to N02; no compilation/banks."""
import collections,datetime,hashlib,json,re,struct,subprocess,sys
from pathlib import Path
R=Path('/mnt/v/masseffect/me1-sw2');O=R/'out/night-20261201/N03-indirect-hash';E=O/'isa-evidence-t1787'
def sha(p):
 h=hashlib.sha256()
 with Path(p).open('rb') as f:
  for b in iter(lambda:f.read(4194304),b''):h.update(b)
 return h.hexdigest()
def read(p):return json.loads(Path(p).read_text('utf-8-sig'))
def dump(p,v):Path(p).write_text(json.dumps(v,indent=2)+'\n')
def resolve(p):return Path(p) if p.startswith('/') else R/p
v=read(O/'verification.json');initial=sha(O/'verification.json')
assert v['checks']['clean_link']==v['checks']['check_nro']=='PASS'
assert 'RESULT: PASS' in (O/'check_nro.log').read_text()
hashes={}
for group in ('artifacts','parent'):
 hashes[group]={}
 for k,a in v[group].items():
  assert sha(resolve(a['path']))==a['sha256'];hashes[group][k]=a['sha256']
isa=read(O/'parent/isa.json');assert isa['status']=='PASS_ISA_ONLY'
assert isa['hashes']['artifacts']['elf_final']==hashes['parent']['elf_final']
ctrl=read(R/'out/133-savedata-names-prepared/isa-final.json')
auditor=R/'out/isa-candidate-runner/templates/audit.py'
assert sha(auditor)==ctrl['hashes']['accredited_auditor_sha256']
ELF=resolve(v['artifacts']['elf_final']['path'])
subprocess.run([sys.executable,str(auditor),str(ELF),str(E/'full-elf.json')],check=True)
scan=read(E/'full-elf.json')
assert scan['elf']==str(ELF) and not scan['prohibited']
assert len(scan['observed_sme_sve'])==20
assert all(x[0] in ('__libgcc_arm_za_disable','__libgcc_arm_tpidr2_save') for x in scan['observed_sme_sve'])
context=dict(ELF=ELF,OUT=E,audit=scan,struct=struct,collections=collections,dump=dump,subprocess=subprocess,Path=Path)
helper=Path(__file__).parent/'elf_checks.py'
assert sha(helper)==isa['guard_helper_sha256']
exec(compile(helper.read_text(),str(helper),'exec'),context)
syms=context['syms'];bytesat=context['bytesat']
# Audit the code that the NRO loader actually receives, including segment padding.
nro=resolve(v['artifacts']['nro']['path']).read_bytes();elfbytes=context['b']
assert nro[16:20]==b'NRO0'
nro_segments=[]
for i,permission in enumerate((5,4,6)):
 off,length=struct.unpack_from('<II',nro,0x20+i*8)
 seg=next(p for p in context['segs'] if p[0]==1 and p[1]==permission)
 assert off==seg[3] and length>=seg[5]
 skip=128 if i==0 else 0
 if i==0:assert nro[:16]==elfbytes[seg[2]:seg[2]+16]
 assert nro[off+skip:off+seg[5]]==elfbytes[seg[2]+skip:seg[2]+seg[5]]
 assert not any(nro[off+seg[5]:off+length])
 nro_segments.append(dict(offset=off,bytes=length,elf_bytes=seg[5],header_skip=skip,padding_zero=True))
dump(E/'nro-elf-binding.json',dict(status='PASS',segments=nro_segments,excluded='First 128 bytes are NRO header; executable contents after header and all RO/data bytes checked'))
for s in ('__wrap_pthread_create','__wrap_nvIoctl','__wrap_nvIoctl2'):assert s in syms
assert not any(s.startswith(('lift_safe_metadata','lift_bounded_tail')) for s in syms)
cmd=read(O/'link-command.json');pcmd=read(O/'parent/link-command.json')
normalize=lambda a:['MAP' if x.startswith('-Wl,-Map,') else 'OUTPUT' if i and a[i-1]=='-o' else x for i,x in enumerate(a)]
assert normalize(cmd['command'])==normalize(pcmd['command'])
for flag in ('--wrap=pthread_create','--wrap=nvIoctl','--wrap=nvIoctl2'):
 assert any(flag in a.split(',') for a in cmd['command'])
def loads(p):return [x.strip() for x in p.read_text().splitlines() if x.startswith('LOAD ')]
assert loads(resolve(v['artifacts']['map']['path']))==loads(resolve(v['parent']['map']['path']))
assert len(loads(resolve(v['artifacts']['map']['path'])))==554
verified={};changed=[];cwd=Path(cmd['cwd'])
selected=read(O/'selected-object.json')[0]
frozen=read(O/'frozen-inputs.json');assert len(frozen)==546
for i,x in enumerate(frozen):
 p=Path(x['path']);assert sha(p)==x['sha256']
 if 466<=i<532:
  target=cwd/p.name
  if p.name=='dispatch_gen.o':
   assert sha(target)==selected['after']['sha256'];changed.append(p.name)
  else:assert sha(target)==x['sha256']
 verified[str(p)]=x['sha256']
assert changed==['dispatch_gen.o']
dump(E/'preserved-input-hashes.json',verified)
obj=cwd/'dispatch_gen.o'
assert sha(obj)==selected['after']['sha256']=='1f38f809955b6c6db3c5ad9ef02d4266328644df66f42c95a3c132bb8baae038'
receipt=read(O/'producer-compile-receipt.json')
assert receipt['object']['sha256']==sha(obj)
assert sha(O/'producer-compile-receipt.json')==read(O/'producer-compose-recipe.json')['receipt_sha256']
assert sha(O/'producer-isa-object.json')=='f0b600cf77a05da67eeb937a40b153430284ce3015f15dee76ca1b126f8998a3'
objscan=read(O/'producer-isa-object.json');assert not objscan['observed_sme_sve'] and not objscan['prohibited'] and objscan['decoded_words']==77
# Apply each of the 11 actual ELF relocations to the delivered object, then compare
# every instruction with the selected linked lookup. No instruction-mask shortcut.
ob=obj.read_bytes();oh=struct.unpack_from('<16sHHIQQQIHHHHHH',ob)
ss=[struct.unpack_from('<IIQQQQIIQQ',ob,oh[6]+i*oh[11]) for i in range(oh[12])]
st=ss[oh[13]];names=ob[st[4]:st[4]+st[5]]
named={names[s[0]:names.index(0,s[0])].decode():s for s in ss}
text=named['.text.recomp_lookup_guest'];code=bytearray(ob[text[4]:text[4]+text[5]])
rel=named['.rela.text.recomp_lookup_guest'];symtab=ss[rel[6]];strings=ss[symtab[6]];strings=ob[strings[4]:strings[4]+strings[5]]
addr,size,_=syms['recomp_lookup_guest'];assert size==len(code)==308
relocations=[]
for pos in range(rel[4],rel[4]+rel[5],rel[9]):
 off,info,addend=struct.unpack_from('<QQq',ob,pos);typ=info&0xffffffff
 no,kind,_,idx,val,_=struct.unpack_from('<IBBHQQ',ob,symtab[4]+(info>>32)*symtab[9])
 name=strings[no:strings.index(0,no)].decode()
 if kind&15==3:
  section_name=next(k for k,x in named.items() if x==ss[idx])
  base={'.bss':'recomp_sample_enabled','.rodata':'recomp_dispatch_index','.data.rel.ro':'recomp_dispatch_rows'}[section_name]
  target=syms[base][0]+val+addend
 else:target=syms[name][0]+addend
 w=struct.unpack_from('<I',code,off)[0];pc=addr+off
 if typ==275:
  imm=((target&~4095)-(pc&~4095))>>12
  w=(w&~0x60ffffe0)|((imm&3)<<29)|(((imm>>2)&0x7ffff)<<5)
 elif typ==277:w=(w&~0x3ffc00)|((target&4095)<<10)
 elif typ==283:
  assert (target-pc)%4==0 and -(1<<27)<=target-pc<(1<<27)
  w=(w&0xfc000000)|(((target-pc)>>2)&0x3ffffff)
 else:raise AssertionError(typ)
 struct.pack_into('<I',code,off,w);relocations.append(dict(offset=off,type=typ,symbol=name or '.bss',target=hex(target)))
assert len(relocations)==9 and bytes(code)==bytesat(addr,size)
assert syms['recomp_lookup_calls'][0]==syms['recomp_sample_enabled'][0]+8
dump(E/'linked-lookup-binding.json',dict(status='PASS',object_sha256=sha(obj),entry=hex(addr),bytes=size,words=size//4,relocations=relocations,exact_relocated_bytes=True))
# Every generated table key and function pointer remains bound to its final symbol.
rows=bytesat(syms['recomp_dispatch_rows'][0],75320*16)
source=R/'out/night-20261201/indirect-counter/baseline.c'
keys=re.findall(r'\{ 0x([0-9a-f]+)ull,',source.read_text());assert len(keys)==75320
for i,k in enumerate(keys):assert struct.unpack_from('<QQ',rows,i*16)==(int(k,16),syms['_fn_0x'+k][0])
dump(E/'linked-table-binding.json',dict(rows=75320,status='PASS',all_keys_and_targets_checked=True,table_sha256=hashlib.sha256(rows).hexdigest()))
indexbytes=bytesat(syms['recomp_dispatch_index'][0],1048576)
assert hashlib.sha256(indexbytes).hexdigest()=='52cc7702bd0d60a2dc3b0216541067b6db7f4cb3f0b39370ce6aaa2d8e31c5b5'
slots=struct.unpack('<262144I',indexbytes);assert sorted(x for x in slots if x)==list(range(1,75321))
assert len(indexbytes)==syms['recomp_dispatch_index'][1]
dump(E/'linked-index-binding.json',dict(status='PASS',sha256=hashlib.sha256(indexbytes).hexdigest(),slots=262144,nonzero=75320,each_row_once=True))
allocated=resolve(v['artifacts']['map']['path']).read_text().split('Linker script and memory map',1)[1]
assert re.search(r'0x[0-9a-f]+\s+0x[0-9a-f]+\s+dispatch_gen\.o',allocated)
assert sha(O/'verification.json')==initial
for group in ('artifacts','parent'):
 for k,a in v[group].items():assert sha(resolve(a['path']))==hashes[group][k]
result=dict(task='T1787',status='PASS_ISA_ONLY',verdict='PASS',global_pass=False,utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),hashes=hashes,verification_sha256=initial,
 integration_reference=v['integration_reference'],auditor_sha256=sha(auditor),guard_helper_sha256=sha(helper),full_elf_audit=scan,executable_coverage=context['cov'],segment_coverage=context['seg_cov'],guards=read(E/'guards.json'),
 preservation=dict(parent='N02',parent_isa_sha256=sha(O/'parent/isa.json'),frozen_inputs=len(verified),exact_load_order=554,link_flags_identical_except_output_paths=True,changed_objects=changed,linked_lookup_words=77,exact_relocations=9,linked_rows=75320),
 evidence={str(p.relative_to(R)):sha(p) for p in E.iterdir() if p.is_file()},
 limits=['ISA compatibility only; no physical startup/performance or ordering proof','N01 inherited barrier weakening remains outside ISA correctness','PARTIAL_DIAGNOSTIC provenance; inherited inputs conserved by hash, not complete source-object provenance','No banks repeated, compilation, link, NRO modification or FTP; independent semantic/startup review remains separate'])
dump(O/'isa.json',result)
print('T1787 PASS_ISA_ONLY',scan['decoded_words'],flush=True)
