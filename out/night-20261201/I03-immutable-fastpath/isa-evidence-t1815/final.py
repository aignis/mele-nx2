"""Final I02 dispatch-ASM relocation binding and verdict; requires completed scan/binding."""
from pathlib import Path
import json,struct,hashlib,datetime
R=Path('/mnt/v/masseffect/me1-sw2');O=R/'out/night-20261201/I03-immutable-fastpath';I=R/'out/night-20261201/I02-quota-native';E=O/'isa-evidence-t1815'
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def readj(p):return json.loads(Path(p).read_text('utf-8-sig'))
def put(n,x):(E/n).write_text(json.dumps(x,indent=2))
v=readj(O/'verification.json');vh=sha(O/'verification.json');assert v['checks']['clean_link']==v['checks']['check_nro']=='PASS'
assert 'RESULT: PASS' in (O/'check_nro.log').read_text()
for x in v['artifacts'].values():assert sha(R/x['path'])==x['sha256']
ns={};exec((R/'out/139-no-stack-dmb/startup-dossier-t1750.py').read_text().split("base=R/'133-savedata")[0],ns);read=ns['read']
b,secs,syms,ph=read(R/v['artifacts']['elf_final']['path']);pf=readj(O/'preflight.json');obj=Path(next(x['after']['path'] for x in pf['substitution'] if x['name']=='bare_dispatch_guest.o'));ob,osecs,osyms,_=read(obj)
assert sha(obj)==next(x['sha256'] for x in v['input_recipe']['objects'] if x['path'].endswith('/bare_dispatch_guest.o'))
# Whole selected .text starts at CALL, then contains JMP. Compare all bytes after all relocations.
text=osecs['.text'];patched=bytearray(ob[text[4]:text[4]+text[5]]);base=syms['_recomp_indirect_call'][3];rel=osecs['.rela.text'];off=struct.unpack_from('<Q',ob,40)[0];ss=[struct.unpack_from('<IIQQQQIIQQ',ob,off+64*i) for i in range(struct.unpack_from('<H',ob,60)[0])];st=ss[rel[6]];z=ss[st[6]];strings=ob[z[4]:z[4]+z[5]];relocs=[]
def at(va,n):
 for s in secs.values():
  if s[1]!=8 and s[3]<=va and va+n<=s[3]+s[5]:return b[s[4]+va-s[3]:s[4]+va-s[3]+n]
 raise ValueError(hex(va))
for pos,info,addend in struct.iter_unpack('<QQq',ob[rel[4]:rel[4]+rel[5]]):
 no,_,_,idx,val,_=struct.unpack_from('<IBBHQQ',ob,st[4]+(info>>32)*24);name=strings[no:strings.index(0,no)].decode();kind=info&0xffffffff
 target=syms[name][3]+addend;pc=base+pos;w=struct.unpack_from('<I',patched,pos)[0]
 if kind==275:
  delta=(target>>12)-(pc>>12);assert -(1<<20)<=delta<(1<<20);imm=delta&0x1fffff;w=(w&~0x60ffffe0)|((imm&3)<<29)|((imm>>2)<<5)
 elif kind==277:w=(w&~0x003ffc00)|((target&4095)<<10)
 elif kind in [282,283]:
  delta=target-pc;assert delta%4==0 and -(1<<27)<=delta<(1<<27);w=(w&~0x03ffffff)|((delta>>2)&0x03ffffff)
 elif kind in [549,551]:
  target+=16 # AArch64 TLS ABI TCB size, matches production guest_context / libnx TP.
  assert 0<=target<(1<<24)
  imm=(target>>12) if kind==549 else target&4095;w=(w&~0x003ffc00)|(imm<<10)
 else:raise AssertionError(kind)
 struct.pack_into('<I',patched,pos,w);relocs.append(dict(offset=hex(pos),type=kind,symbol=name,target=hex(target)))
assert len(relocs)==40 and sum(x['type'] in [549,551] for x in relocs)==8
assert bytes(patched)==at(base,len(patched))
assert syms['_recomp_indirect_jump'][3]-base==osyms['_recomp_indirect_jump'][3]
put('linked-quota-dispatch.json',dict(status='PASS',entry=hex(base),bytes=len(patched),all_relocated_bytes_equal=True,relocations=relocs,TLS_abi_TCB_bytes=16,object_sha256=sha(obj)))
# Stage providers actually selected by link: exact runtime inputs and explicit map providers.
cwd=Path(readj(O/'link-command.json')['cwd']);frozen=readj(O/'frozen-inputs.json')
for x in frozen:
 assert sha(x['path'])==x['sha256']
for x in frozen[466:532]:assert sha(cwd/Path(x['path']).name)==x['sha256']
m=(R/v['artifacts']['map']['path']).read_text();allocated=m.split('Linker script and memory map',1)[1]
import re
for name in ['bare_dispatch_guest.o','dispatch_gen.o']:
 assert re.search(r'0x[0-9a-f]+\s+0x[0-9a-f]+\s+'+re.escape(name),allocated)
for name in ['__wrap_pthread_create','__wrap_nvIoctl','__wrap_nvIoctl2']:assert name in syms
assert not any(n.startswith(('lift_safe_metadata','lift_bounded_tail')) for n in syms)
for n in ['nro-elf-binding.json','segment-coverage.json','input-preservation.json','linked-dispatcher.json','linked-table-index.json','libgcc-final.json','linked-quota-dispatch.json']:assert readj(E/n)['status']=='PASS'
scan=readj(E/'isa.json');cov=readj(E/'coverage.json');guards=readj(E/'guards.json');assert not scan['prohibited'] and len(scan['observed_sme_sve'])==20 and guards['readonly_zero']
assert cov['raw_all_executable_words']==sum(x['bytes']//4 for x in readj(E/'segment-coverage.json')['executable_segments'])
assert sha(O/'verification.json')==vh
for x in v['artifacts'].values():assert sha(R/x['path'])==x['sha256']
assert readj(E/'inheritance.json')['status']=='PASS'
assert readj(E/'immutable-binding.json')['row_fn_RELR_executable_count']==75320
result=dict(immutable_binding=readj(E/'immutable-binding.json'),inheritance=readj(E/'inheritance.json'),task='T1815',status='PASS_ISA_ONLY',verdict='PASS',global_pass=False,utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),hashes=dict(artifacts={k:x['sha256'] for k,x in v['artifacts'].items()},verification=vh,parent_isa=sha(I/'isa.json'),preflight=sha(O/'preflight.json')),scope='FULL_FINAL_ELF_DECODER_AND_RAW_COVERAGE_PLUS_INCREMENTAL_RELOCATION_BINDING',full_elf_audit=scan,executable_coverage=cov,guards=guards,raw_word_scan=readj(E/'raw-word-scan.json'),executable_segment_coverage=readj(E/'segment-coverage.json'),binding=readj(E/'nro-elf-binding.json'),preservation=dict(total_inputs=546,unchanged_inputs=544,changed=['bare_dispatch_guest.o','dispatch_gen.o'],LOAD_count=554,text_delta_bytes=len(patched)-1208,all_DMB_preserved=True,staged_runtime_hashes_checked=66),linked_quota_dispatch=readj(E/'linked-quota-dispatch.json'),linked_lookup=readj(E/'linked-dispatcher.json'),linked_rows_index=readj(E/'linked-table-index.json'),integration_reference=v['integration_reference'],evidence={str(p.relative_to(R)):sha(p) for p in E.iterdir() if p.is_file()},candidate_modified=False,physical_validation=False,limits=['ISA compatibility only; no physical startup/performance, functional or weak-order proof','PARTIAL_DIAGNOSTIC inherited source-object provenance; no global PASS','20 SME/SVE observations exclusively in readonly-zero guarded libgcc helpers; no unwinder cntd exception','First 128 NRO bytes are generated header; remaining mapped bytes and zero alignment padding match ELF','Independent semantic/startup review separate; no compilation, link, repeated functional banks or FTP'])
(O/'isa.json').write_text(json.dumps(result,indent=2));print('PASS_ISA_ONLY',scan['decoded_words'],v['artifacts']['nro']['sha256'])
