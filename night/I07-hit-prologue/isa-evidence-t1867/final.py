from pathlib import Path
import hashlib,json,datetime,subprocess,re
R=Path('/mnt/v/masseffect/me1-sw2');O=R/'out/night-20261201/I07-hit-prologue';E=O/'isa-evidence-t1867';I=O.parent/'I06-packed-cache';Q=O.parent/'indirect-hit-prologue'
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def rd(p):return json.loads(Path(p).read_text('utf-8-sig'))
v=rd(O/'verification.json');vh=sha(O/'verification.json');parent=rd(I/'isa.json');assert parent['status']=='PASS_ISA_ONLY'
assert parent['hashes']['verification']==sha(I/'verification.json')
for p,h in parent['evidence'].items():assert sha(R/p)==h,p
for k,x in v['artifacts'].items():assert sha(R/x['path'])==x['sha256']
assert v['artifacts']['nro']['sha256']=='e8fd78e3dc4cf00bb874da89d49f4d8250c26bd0d1f9af0296bed68d3779612e'
assert v['artifacts']['elf_final']['sha256']=='731fe5ce2dd591ec9faf36dd6f1083ec0ccfaa51d4e4d70a95bdc79fb271458c'
a=rd(I/'frozen-inputs.json');b=rd(O/'frozen-inputs.json');assert len(a)==len(b)==546
changed=[(x,y) for x,y in zip(a,b) if x['sha256']!=y['sha256']];assert len(changed)==1 and changed[0][0]['sha256']==rd(O/'selected-object.json')[0]['before']['sha256']
assert changed[0][1]['sha256']==sha(Q/'ON.o')
for x in b:assert sha(x['path'])==x['sha256']
sub=rd(O/'selected-object.json')[0]
for key in ['before','after','receipt']:
 x=sub[key];p=Path(x['path']);p=p if p.is_absolute() else R/p;assert sha(p)==x['sha256']
# Independently decode selected object; final full scan and relocation replay cover its consumers.
subprocess.run(['python3',str(R/'out/133-savedata-names-isa/audit.py'),str(Q/'ON.o'),str(E/'object-isa.json')],check=True,stdout=subprocess.DEVNULL)
obj=rd(E/'object-isa.json');assert not obj['prohibited'] and not obj['observed_sme_sve']
for name in ['nro-elf-binding','segment-coverage','input-preservation','linked-dispatcher','linked-table-index','libgcc-final','linked-quota-dispatch','packed64']:assert rd(E/(name+'.json'))['status']=='PASS'
scan=rd(E/'isa.json');guards=rd(E/'guards.json');assert not scan['prohibited'] and guards['readonly_zero'] and len(scan['observed_sme_sve'])==20
# Explicit X-register payload loads/stores are decoded from the complete relocated ASM.
ns={};exec((R/'out/139-no-stack-dmb/startup-dossier-t1750.py').read_text().split("base=R/'133-savedata")[0],ns)
raw,secs,syms,ph=ns['read'](R/v['artifacts']['elf_final']['path']);lo=syms['_recomp_indirect_call'][3];size=rd(E/'linked-quota-dispatch.json')['bytes']
dis=subprocess.check_output(['llvm-objdump-19','-d','--start-address='+str(lo),'--stop-address='+str(lo+size),str(R/v['artifacts']['elf_final']['path'])]).decode();(E/'packed-final.dis').write_text(dis)
access=[line for line in dis.splitlines() if re.search(r'\bldr\s+x2, \[x1, x16, lsl #3\]|\bstr\s+x6, \[x4\]',line)];assert len(access)==4,access
(E/'packed-access64.json').write_text(json.dumps(dict(status='PASS',accesses=access,word_bytes=8,object_text_all_relocations_replayed=True),indent=2))
assert rd(E/'call-jmp-exits.json')['status']=='PASS_STATIC'
assert sha(O/'verification.json')==vh
result=dict(task='T1867',status='PASS_ISA_ONLY',verdict='PASS',global_pass=False,utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),hashes=dict(artifacts={k:x['sha256'] for k,x in v['artifacts'].items()},verification=vh,parent_isa=sha(I/'isa.json'),recipe=sha(Q/'compose-recipe.json')),scope='HASH_INHERITED_I06_PLUS_CHANGED_ASM_RELOCATION_REPLAY_AND_FULL_FINAL_SCAN',full_elf_audit=scan,guards=guards,preservation=dict(total=546,unchanged=545,changed=['bare_dispatch_guest.o ON']),evidence={str(p.relative_to(R)):sha(p) for p in E.iterdir() if p.is_file()},candidate_modified=False,physical_validation=False,limits=['ISA only; functional correctness, weak ordering, lifetime and performance are separate','PARTIAL_DIAGNOSTIC inherited source-object provenance; no global PASS','20 SME/SVE observations exclusively in independently revalidated readonly-zero guarded libgcc helpers; no unwinder cntd exception','Final libgcc five-patch replay exact; no parent address inheritance','ELF mapped bytes match NRO except generated first128-byte header; alignment padding zero','All changed ASM text relocations replayed, including TLS ABI TCB16; 75320 full64 keys/RVAs and executable destinations checked','Prepublication evidence in preconstructor-publication.json; sole independent review pending Investigator permission block','Indirect register values retain inherited ABI/runtime contract; static branch inventory is not a proof of all dynamic destinations','I07 offline; sole independent review pending permission; SD9/10 with last slot reserved for I06','No build, banks, FTP or physical validation'])
(O/'isa.json').write_text(json.dumps(result,indent=2)+'\n');print(result['status'],scan['decoded_words'])
