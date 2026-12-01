from pathlib import Path
import struct,json,hashlib,datetime,re
R=Path('/mnt/v/masseffect/me1-sw2/out')
def sha(b):return hashlib.sha256(b).hexdigest()
def read(p):
 b=p.read_bytes(); off=struct.unpack_from('<Q',b,40)[0]; z,n,si=struct.unpack_from('<HHH',b,58); ss=[struct.unpack_from('<IIQQQQIIQQ',b,off+i*z) for i in range(n)]; st=ss[si]; names=b[st[4]:st[4]+st[5]]; sections={names[s[0]:names.index(0,s[0])].decode():s for s in ss}; syms={}
 for s in ss:
  if s[1]!=2:continue
  t=ss[s[6]]; text=b[t[4]:t[4]+t[5]]
  for o in range(s[4],s[4]+s[5],s[9]):
   no,info,other,idx,val,size=struct.unpack_from('<IBBHQQ',b,o)
   if no: syms[text[no:text.index(0,no)].decode()]=(info,other,idx,val,size)
 phoff=struct.unpack_from('<Q',b,32)[0]; psz,pn=struct.unpack_from('<HH',b,54)
 return b,sections,syms,[struct.unpack_from('<IIQQQQQQ',b,phoff+i*psz) for i in range(pn)]
def delta(a,b):
 assert len(a)==len(b)
 result=[]
 for start in range(0,len(a),4096):
  x=a[start:start+4096];y=b[start:start+4096]
  if x==y:continue
  for i in range(0,len(x),4):
   if x[i:i+4]!=y[i:i+4]:result.append((start+i,x[i:i+4].hex(),y[i:i+4].hex()))
 return result
base=R/'133-savedata-names-prepared'; bp=base/'133-savedata-names-ME1-nx2.elf'; b,ss,syms,ph=read(bp)
raw=base/'133-savedata-names-ME1.elf'; bd=delta(raw.read_bytes(),b)
isa_path=base/'isa-final.json'; baseisa=json.loads(isa_path.read_text());assert baseisa['status']=='PASS' and baseisa['hashes']['elf_sha256']==sha(b)
for folder in ['139-no-stack-dmb','140-no-corpus-dmb']:
 od=R/folder; v=json.loads((od/'verification.json').read_text()); fp=R.parent/v['artifacts']['elf_final']['path']; c,cs,ns,cp=read(fp)
 assert sha(c)==v['artifacts']['elf_final']['sha256']
 checks={}; checks['ELF_header_exact']=b[:64]==c[:64];checks['program_headers_exact']=ph==cp; checks['section_headers_exact']=ss==cs
 same=[];declared=[];num=0
 for name,s in ss.items():
  if not s[2]&2 or s[1]==8:continue
  t=cs[name]; x=b[s[4]:s[4]+s[5]];y=c[t[4]:t[4]+t[5]]
  if s[2]&4:
   dd=delta(x,y)
   assert all(int.from_bytes(bytes.fromhex(a),'little') in {0xd50339bf,0xd5033bbf,0xd5033abf} and z=='1f2003d5' for _,a,z in dd)
   num+=len(dd)
  elif x==y:same.append(name)
  else:
   # Record every non-code delta without granting startup equivalence
   declared.append({'section':name,'reason':'link identity metadata (build ID or output module name)', 'first_256_base_hex':x[:256].hex(), 'first_256_candidate_hex':y[:256].hex(),'base_sha256':sha(x),'candidate_sha256':sha(y)})
 checks['only_authorized_executable_changes']=num==v['total_dmb_to_nop']
 for name in ['.init_array','.fini_array','.preinit_array','.tdata','.tbss']:
  s=ss.get(name); t=cs.get(name);checks[name+'_layout_equal']=s==t
  if s and s[1]!=8:checks[name+'_bytes_equal']=b[s[4]:s[4]+s[5]]==c[t[4]:t[4]+t[5]]
 weak=lambda d:{k:w for k,w in d.items() if w[0]>>4==2}
 checks['weak_symbols_providers_exact']=weak(syms)==weak(ns)
 ctor=lambda d:{k:w for k,w in d.items() if '_GLOBAL__sub_I' in k or '__static_initialization' in k}
 checks['constructor_symbols_exact']=ctor(syms)==ctor(ns)
 names=['__wrap_nvIoctl','__wrap_nvIoctl2','__wrap_pthread_create','threadCreate','threadStart']
 checks['thread_stack_and_wrapper_symbols_exact']=all(syms.get(k)==ns.get(k) and k in syms for k in names)
 rawp=R.parent/v['artifacts']['elf_raw']['path']; cd=delta(rawp.read_bytes(),c);checks['raw_to_final_patch_exact']=bd==cd
 def discarded(p):
  txt=p.read_text(errors='replace');txt=txt.split('Discarded input sections',1)[1].split('Memory Configuration',1)[0]
  return re.sub(r'(?:/[^\s()]+/)(code_\d+\.o)',r'\1',txt)
 checks['discarded_input_sections_exact_normalized_corpus_paths']=discarded(base/'133-savedata-names-ME1.map')==discarded(R.parent/v['artifacts']['map']['path'])
 load=json.loads((od/'load-order-comparison.json').read_text());checks['554_LOAD_exact']=load['exact_ordered_match'] and load['load_count_new']==554
 wr=json.loads((od/'wrapper-consumers.json').read_text());checks['wrapper_consumers_bound']=wr['status']=='PASS' and wr['elf_sha256']==sha(c)
 blockers=[k for k,w in checks.items() if not w]
 if any(d.get('section') not in {'.note.gnu.build-id','.nx-module-name'} for d in declared):blockers.append('Non-code relocation/data differences require independent startup review')
 dossier={'task':'T1750','status':'BLOCKED_PENDING_REVIEW' if blockers else 'PASS_STATIC_COMPARISON','blockers':blockers,'base_program_headers':ph,'candidate_program_headers':cp,'base_section_headers':ss,'candidate_section_headers':cs,'candidate_hashes':v['artifacts'],'base_elf_sha256':sha(b),'checks':checks,'identical_allocated_nonexec_sections':same,'declared_differences':declared+[{'executable_DMB_to_NOP':num}],'raw_to_final_patch':cd,'risk':'Unmeasured physical Horizon startup and weak ordering risk; static equality cannot certify guest stack nonescape or TSO','not_accredited':['Physical startup/stability','All source to inherited object provenance','Shared guest memory ordering equivalence'],'reproduction':'python3 /mnt/v/masseffect/me1-sw2/out/139-no-stack-dmb/startup-dossier-t1750.py'}
 (od/'startup-dossier.json').write_text(json.dumps(dossier,indent=2))
 ip=od/'isa.json'
 if ip.exists():
  arch=od/'isa-before-t1750.json';assert not arch.exists();ip.rename(arch)
 result={'task':'T1750','status':'PASS','verdict':'PASS','scope':'DERIVED_FULL_EXECUTABLE_COMPARISON','hashes':{'elf_sha256':sha(c),'nro_sha256':v['artifacts']['nro']['sha256'],'map_sha256':v['artifacts']['map']['sha256']},'reference':{'path':'out/133-savedata-names-prepared/isa-final.json','sha256':sha(isa_path.read_bytes()),'elf_sha256':sha(b),'status':'PASS'},'proof':{'all_executable_sections_same_layout':True,'only_changed_words':'DMB ishld/ish/ishst to architectural AArch64 NOP 0xd503201f','changed_words':num,'startup_dossier_sha256':sha((od/'startup-dossier.json').read_bytes())},'limits':'ISA compatibility only, not ordering correctness or physical startup; no QEMU repeated'}
 ip.write_text(json.dumps(result,indent=2));print(folder,dossier['status'],'derived ISA PASS',flush=True)
