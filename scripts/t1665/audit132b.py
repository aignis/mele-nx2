from pathlib import Path
import json,hashlib,subprocess,re,importlib.util,inspect,difflib
V=Path('V:/masseffect/me1-sw2'); C=V/'out/132b-cpu-memory-selfcheck-prepared'; B=V/'out/132-cpu-memory-probe-prepared'; R=V/'out/132-cpu-memory-probe-isa'; O=V/'out/132b-cpu-memory-selfcheck-isa'; O.mkdir(exist_ok=True)
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def read(p):return json.loads(Path(p).read_text(encoding='utf-8-sig'))
def dump(n,j):(O/n).write_text(json.dumps(j,indent=2)+'\n')
v=read(C/'verification.json'); base=read(B/'receipt.json'); ref=read(R/'result.json'); assert ref['status']=='PASS'
module=O/'audit133-original.py';module.write_bytes(subprocess.check_output(['git','show','7805479783c67adf221ddbb4d697335fc1aac1d8:scripts/t1601/audit133.py']))
spec=importlib.util.spec_from_file_location('auditor',module);a=importlib.util.module_from_spec(spec);spec.loader.exec_module(a)
assert sha(R/'audit.py')==a.ACCREDITED_AUDITOR_SHA256
elf=Path(v['ELF']['path'].replace('/mnt/v/','V:/'));nro=Path(v['NRO']['path'].replace('/mnt/v/','V:/'));mp=C/'132b-cpu-memory-selfcheck.map'
inputs=[elf,nro,mp,C/'verification.json',R/'result.json',B/'132-cpu-memory-probe-nx2.elf',B/'132-cpu-memory-probe.nro']
before={str(p):sha(p) for p in inputs}
assert sha(elf)==v['ELF']['sha256'];assert sha(nro)==v['NRO']['sha256']=='2bf0ed81c229262e0b5414219d7b6faf4916ae0012432221fd96b4b2cc6f43ef'
assert sha(inputs[-2])==ref['binding']['elf_sha256'];assert sha(inputs[-1])==ref['binding']['nro_sha256']
assert v['inherited_archives']['files']==base['effective_archives']
for p,h in base['effective_archives'].items():
 actual=subprocess.check_output(['wsl','-d','Ubuntu','--','sha256sum',p],text=True).split()[0] if not p.startswith('/mnt/v/') else sha(p.replace('/mnt/v/','V:/'))
 assert actual==h,p
lc=read(C/'link-command.json');bl=read(B/'link-command.json');assert lc['command']==[x.replace(bl['cwd'],lc['cwd']).replace('132-cpu-memory-probe','132b-cpu-memory-selfcheck') for x in bl['command']]
tools=a.detect_tools();eb=elf.read_bytes();phs,secs,sname,syms=a.parse_elf(eb)
# GNU map input sections: ignore discarded zero-address sections and retain all executable selections.
def selections(path,ex):
 text=path.read_text().split('Linker script and memory map',1)[1];pat=r'^ (\.[^\s]+)\s*\n?\s*(0x[0-9a-f]+)\s+(0x[0-9a-f]+)\s+(\S+\.o(?:\))?)\s*$';rows=[]
 for m in re.finditer(pat,text,re.M):
  section,addr,size,owner=m.groups();addr=int(addr,16);size=int(size,16)
  if size and section.startswith(('.text','.init','.fini','.plt','.crt0')) and any(s[3]<=addr and addr+size<=s[3]+s[5] for s in ex):
   owner=re.sub(r'^.*/(probe132\.o|main132\.o)$',r'\1',owner);rows.append(dict(section=section,address=addr,bytes=size,owner=owner))
 return rows
be=(B/'132-cpu-memory-probe-nx2.elf').read_bytes();_,bs,bn,_=a.parse_elf(be)
old=selections(B/'132-cpu-memory-probe.map',[s for s in bs if s[2]&4]);new=selections(mp,[s for s in secs if s[2]&4]);assert old and new
oldkeys={(r['owner'],r['section'],r['bytes']) for r in old};changed=[r for r in new if '.a(' not in r['owner'] or (r['owner'],r['section'],r['bytes']) not in oldkeys]
assert changed
# Audit linked new selections, including library members newly selected by selfcheck.
def scan_range(row):
 lo=row['address'];hi=lo+row['bytes'];txt=subprocess.check_output([tools['llvm_objdump'],'-d',f'--start-address={lo}',f'--stop-address={hi}',str(elf)],text=True)
 decoded=0;bad=[];obs=[]
 for line in txt.splitlines():
  if a.DEC_RE.match(line):
   decoded+=1
   if a.PROH_RE.search(line.lower()):bad.append(line.strip())
   if a.OBS_RE.search(line.lower()):obs.append(line.strip())
 assert not bad and not obs,(row,bad,obs)
 assert decoded==row['bytes']//4,(row,decoded)
 return dict(**row,decoded_words=decoded,prohibited=bad,observed_sme_sve=obs)
linked=[scan_range(r) for r in changed];dump('linked-delta.json',linked)
objects={}
for obj in v['new_objects']:
 p=V/obj['path'];selected=Path('V:/masseffect/build/t1659-probe-selfcheck')/obj['name'];inputs += [p,selected];before.update({str(q):sha(q) for q in (p,selected)});assert sha(p)==sha(selected)==obj['sha256']
 r=a.run_full_disassembly(tools['llvm_objdump'],p,0,1<<63);assert not r['prohibited'] and not r['observed_sme_sve'];dump(obj['name']+'.isa.json',r)
 ob=p.read_bytes();_,ss,nn,_=a.parse_elf(ob);cov,counts,hits=a.run_raw_word_scan(ob,ss,nn);assert not hits
 objects[obj['name']]=dict(sha256=sha(p),selected_path=str(selected),decoded_words=r['decoded_words'],raw_words=sum(s['words'] for s in cov),raw_hits=hits)
# Guard proofs rerun at relocated addresses, without rescanning inherited code.
guards=a.verify_guards(eb,phs,secs,syms,tools['llvm_objdump'],elf,O);segments=a.verify_segments(eb,phs,secs,sname)
a.EXPECTED_BUILD_ID=v['build_id_elf'][:32];a.EXPECTED_ELF_SHA256=sha(elf);a.EXPECTED_NRO_SHA256=sha(nro)
original=inspect.getsource(a.verify_elf_to_nro);adapted=original.replace('elf.parent / "binary" / "converted.nro"','Path('+repr(str(nro))+')');assert adapted!=original
(O/'binding-path.diff').write_text(''.join(difflib.unified_diff(original.splitlines(True),adapted.splitlines(True))));exec(adapted,a.__dict__)
binding=a.verify_elf_to_nro(elf,nro,eb,phs,secs,sname,O,None)
# Ensure map accounts for the complete executable sections; gaps must be zero/NOP.
intervals=sorted((r['address'],r['address']+r['bytes']) for r in new);gaps=[]
for s in secs:
 if not s[2]&4 or not s[5]:continue
 pos=s[3]
 for lo,hi in intervals:
  if lo<s[3] or hi>s[3]+s[5]:continue
  assert lo>=pos,(hex(lo),hex(hi),hex(pos))
  if lo>pos:gaps.append((pos,lo))
  pos=hi
 if pos<s[3]+s[5]:gaps.append((pos,s[3]+s[5]))
for lo,hi in gaps:
 data=a.read_elf_bytes_at(eb,secs,lo,hi-lo);assert len(data)%4==0;assert all(data[i:i+4] in (b'\0'*4,bytes.fromhex('1f2003d5')) for i in range(0,len(data),4)),(hex(lo),hex(hi))
hashes={str(p):sha(p) for p in inputs};assert hashes==before;dump('inputs.json',hashes)
result=dict(task='T1665 (ISA de sonda 132b)',status='PASS',scope='INCREMENTAL',policy='#745 standalone probe OFF by default',reference=dict(result=str(R/'result.json'),sha256=sha(R/'result.json'),binding=ref['binding']),hashes=hashes,objects=objects,linked_delta=dict(selections=len(linked),decoded_words=sum(r['decoded_words'] for r in linked),library_selections=sum('.a(' in r['owner'] for r in linked),evidence=str(O/'linked-delta.json')),inherited=dict(archives=base['effective_archives'],executable_selections=len(new)-len(changed),mode='ISA inherited from approved 132 by unchanged archive bytes and map input-section identity; not compilation provenance'),map_coverage=dict(input_sections=len(new),padding_bytes=sum(hi-lo for lo,hi in gaps),padding_only_zero_or_NOP=True),guards=guards,segments=segments,binding=binding,prohibited_count=0,candidate_modified=False,candidate_recompiled=False,global_provenance='NOT_ACCREDITED',FTP=False,physical='NOT_RUN',auditor_sha256=a.ACCREDITED_AUDITOR_SHA256,module_sha256=sha(module),tools=tools,limits=['Static incremental ISA audit; no physical validation or global source-to-object provenance.','Inherited archives conserved by hash only; no new compilation accreditation.','Relocated inherited archive instructions are not rescanned; all new executable selections and direct/startup object sections are decoded; startup objects lack reference input hashes.','20 conditional SME/SVE observations inherited from reference helpers; relocated readonly-zero guards checked again.'])
assert all(sha(p)==h for p,h in hashes.items());dump('result.json',result);(C/'isa-final.json').write_text(json.dumps(result,indent=2)+'\n');print('PASS',result['linked_delta'],objects)
