from pathlib import Path
import json,struct,hashlib,subprocess,bisect
R=Path('/mnt/v/masseffect/me1-sw2');O=R/'out/night-20261201/I07-hit-prologue';P=R/'out/133-savedata-names-prepared'
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def put(n,v):(O/n).write_text(json.dumps(v,indent=2))
art=json.loads((O/'artifacts.json').read_text());parent={'artifacts':json.loads((O/'preflight.json').read_text())['parent_artifacts']}
ns={};exec((R/'out/139-no-stack-dmb/startup-dossier-t1750.py').read_text().split("base=R/'133-savedata")[0],ns);read=ns['read']
b,ss,syms,ph=read(R/parent['artifacts']['elf_final']['path']);c,cs,nsym,cp=read(R/art['elf_final']['path'])
sections=[]
for n in sorted(ss.keys()|cs.keys()):
 s=ss.get(n);t=cs.get(n)
 if not s or not t:sections.append(dict(section=n,presence_changed=True));continue
 if s[2]&2:
  x=b[s[4]:s[4]+s[5]] if s[1]!=8 else b'';y=c[t[4]:t[4]+t[5]] if t[1]!=8 else b''
  sections.append(dict(section=n,parent_header=s,candidate_header=t,content_equal=x==y,parent_sha256=hashlib.sha256(x).hexdigest(),candidate_sha256=hashlib.sha256(y).hexdigest()))
# Reuse established scanner definitions only, without invoking L01 composition.
source=(R/'out/night-20261201/L01-renderer-lab/finalize.py').read_text();exec(source[source.index('def init_rows'):source.index('bc=consumers')])
bc=consumers(b,ss,syms);cc=consumers(c,cs,nsym)
assert {k:[(x['owner'],x['offset']) for x in v] for k,v in bc.items()}=={k:[(x['owner'],x['offset']) for x in v] for k,v in cc.items()}
put('wrapper-consumers.json',dict(status='PASS_STATIC',parent=bc,candidate=cc,symbols={k:dict(parent=syms[k],candidate=nsym[k]) for k in wr}))
# Every row target relocation in selected ET_REL must resolve to the final symbol value.
obj=Path(next(x['path'] for x in json.loads((O/'frozen-inputs.json').read_text()) if Path(x['path']).name=='dispatch_gen.o'));ob,osec,osym,_=read(obj)
shoff=struct.unpack_from('<Q',ob,40)[0];cnt=struct.unpack_from('<H',ob,60)[0];osh=[struct.unpack_from('<IIQQQQIIQQ',ob,shoff+64*i) for i in range(cnt)]
rel=osec['.rela.data.rel.ro'];symsec=osh[rel[6]];strsec=osh[symsec[6]];strings=ob[strsec[4]:strsec[4]+strsec[5]]
def filepos(secs,va):
 for s in secs.values():
  if s[1]!=8 and s[3]<=va<s[3]+s[5]:return s[4]+va-s[3]
 raise ValueError(hex(va))
rows=[];base=nsym['recomp_dispatch_rows'][3]
for off,info,addend in struct.iter_unpack('<QQq',ob[rel[4]:rel[4]+rel[5]]):
 assert info&0xffffffff==257
 nameoff=struct.unpack_from('<I',ob,symsec[4]+(info>>32)*24)[0];name=strings[nameoff:strings.index(0,nameoff)].decode();expected=nsym[name][3]+addend
 actual=struct.unpack_from('<Q',c,filepos(cs,base+off))[0];assert actual==expected,(name,actual,expected)
 rows.append((off,name,addend,expected))
assert len(rows)==75320
put('row-relocations.json',dict(status='PASS',count=len(rows),elf_sha256=art['elf_final']['sha256'],table_address=hex(base),rows=rows))
# Exact final patch offsets and exhaustive byte delta.
raw=(R/art['elf_raw']['path']).read_bytes();patchns={};exec((R/'out/night-20261201/I01-dispatch-control/tools/patch_replay_libgcc.py').read_text().split("if __name__")[0],patchns)
assert patchns['patch'](bytearray(raw))==c
patches=[]
for name,delta,expected,kind in patchns['PATCHES']:
 pos=filepos(cs,nsym[name][3]+delta);patches.append(dict(symbol=name,delta=delta,file_offset=pos,address=nsym[name][3]+delta,before=hex(struct.unpack_from('<I',raw,pos)[0]),after=hex(struct.unpack_from('<I',c,pos)[0])))
put('libgcc-final-offsets.json',dict(status='PASS',patches=patches,exhaustive_output_equal=True,script_sha256=sha(R/'out/night-20261201/I01-dispatch-control/tools/patch_replay_libgcc.py')))
ctors=lambda d:{k:v for k,v in d.items() if '_GLOBAL__sub_I' in k}
assert ctors(syms).keys()==ctors(nsym).keys()
initializers=dict(parent=init_rows(b,ss,syms),candidate=init_rows(c,cs,nsym))
assert {k:[x['symbol'] for x in v] for k,v in initializers['parent'].items()}=={k:[x['symbol'] for x in v] for k,v in initializers['candidate'].items()}
put('startup-dossier.json',dict(task='T1866',status='READY_FOR_INDEPENDENT_REVIEW',artifacts=art,parent=parent['artifacts'],parent_program_headers=ph,candidate_program_headers=cp,allocated_sections=sections,initializers=initializers,constructors=dict(parent=ctors(syms),candidate=ctors(nsym)),tls=[s for s in sections if s['section'] in ['.tdata','.tbss']],wrapper_consumers='wrapper-consumers.json',providers='554 ordered LOAD exact; 545 unchanged inputs; only bare_dispatch_guest.o replaced',declared_changes=['I02 exact quota/corpus/lift_dispatch; sole bare_dispatch_guest.o packed ASM ON; old barrier branch preserved in producer OFF comparison','New hidden BSS payload32768 aligned64; no new TLS/constructor; final lifetime/memory gates remain separate','75320 final row pointers individually checked against symbol+addend'],row_relocations='row-relocations.json',libgcc='libgcc-final-offsets.json',pending=['Independent TLS pointer semantic and provider review','Final ISA','Physical startup','Inherited full source-object provenance']))
put('verification.json',dict(task='T1866',variant_id='I07-hit-prologue',status='READY_FOR_PARALLEL_REVIEW_AND_ISA',artifacts=art,parent=parent['artifacts'],integration_reference=json.loads((O/'repository-identity.json').read_text()),input_recipe=json.loads((R/'out/night-20261201/indirect-hit-prologue/compose-recipe.json').read_text()),checks=dict(clean_link='PASS',check_nro='PASS',ordered_LOAD_554='PASS',unchanged_inputs_545='PASS',row_relocations_75320='PASS',libgcc_final_offsets='PASS',wrappers_consumers='PASS_STATIC',banks='Producer banks reused by frozen hash, not repeated'),startup_dossier=str((O/'startup-dossier.json').relative_to(R)),delivery_classification='PARTIAL_DIAGNOSTIC',provenance='New ON bare_dispatch_guest compile receipt; inherited inputs hash preserved without complete source-object provenance',gates=dict(review='PENDING',isa='PENDING',ftp=False),ftp=False))
print('VERIFICATION_READY',art['nro'])
