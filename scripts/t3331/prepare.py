"""Reusable input ISA by SHA256 only. Never accepts an ELF or NRO."""
import sys,json,hashlib,subprocess,io,tarfile
from pathlib import Path
W=Path(__file__).resolve().parents[2];sys.path.insert(0,str(W/'scripts/t3199'));from compare import parse,sha
R=Path('/mnt/v/masseffect/me1-sw2');O=R/'out/t3331';O.mkdir(exist_ok=True);B=Path('/tmp/me1-build/t3331');B.mkdir(parents=True,exist_ok=True)
G=['git','--git-dir='+str(R/'.git')];p=R/'out/t3290/verdict.json';v=json.loads(p.read_text());receipt=json.loads(subprocess.check_output(G+['show','466cf3c7:metadata/tasks/T3290/receipt.json']))
assert sha(p)==receipt['verdict_sha256'];assert v['status']=='PASS_INCREMENTAL_INPUT_AND_LINKED_ISA';d=R/'out/t3290/delta.json';assert sha(d)==v['delta_sha256'];delta=json.loads(d.read_text());base=json.loads((R/'out/t3290/preparation.json').read_text())['baseline']
for x in delta['removed']:base.pop(x)
for x in delta['changed']:base[x['input']]=x['after']
assert len(base)==delta['candidate_inputs']
auditor=R/'out/133-savedata-names-isa/audit.py';assert sha(auditor)==v['auditor_sha256']
def archive(path):
 data=Path(path).read_bytes();assert data[:8]==b'!<arch>\n';pos=8;strings=b'';members={}
 while pos<len(data):
  header=data[pos:pos+60];assert len(header)==60 and header[58:]==b'`\n';size=int(header[48:58]);name=header[:16].decode().strip();payload=data[pos+60:pos+60+size];pos+=60+size+(size&1)
  if name=='//':strings=payload;continue
  if name in ['/','/SYM64/']:continue
  if name.startswith('/')and name[1:].isdigit():offset=int(name[1:]);name=strings[offset:strings.index(b'/\n',offset)].decode()
  else:name=name.rstrip('/')
  assert name not in members;members[name]=payload
 return members
accepted={h:dict(input=p,proof='Exact object hash accepted by T3290 boundary')for p,h in base.items()if not p.endswith('.a')}
reference_members={r['input']for r in parse(R/'out/t3280/switch.map')[1]}
archives={}
for path,h in base.items():
 if not path.endswith('.a'):continue
 assert sha(path)==h
 with Path(path).open('rb')as f:magic=f.read(8)
 if magic!=b'!<arch>\n':continue # hashed linker INPUT scripts are not archives
 members=archive(path)
 for member,payload in members.items():
  full=path+'('+member+')'
  if full in reference_members:accepted[hashlib.sha256(payload).hexdigest()]=dict(input=full,archive_sha256=h,proof='Exact previously linked archive member bytes accepted by T3290 boundary')
C=R/'out/t3325';map_hash=sha(C/'switch.map');loads,spans=parse(C/'switch.map');candidates={p:sha(p)for p in loads};cachepath=O/'input-cache.json';cache=json.loads(cachepath.read_text())if cachepath.exists()else {};rows=[]
for logical,h in sorted(candidates.items()):
 if h==base.get(logical):continue
 physical=Path(logical);is_archive=physical.suffix=='.a';members=archive(physical)if is_archive else None
 used=sorted({s['input']for s in spans if s['input']==logical or s['input'].startswith(logical+'(')})
 for full in used:
  member=full[len(logical)+1:-1]if is_archive else physical.name;payload=members[member]if is_archive else physical.read_bytes();digest=hashlib.sha256(payload).hexdigest()
  if digest in accepted:rows.append(dict(input=full,sha256=digest,status='REUSED_ACCEPTED_HASH',reference=accepted[digest]));continue
  if digest in cache:
   proof=cache[digest];assert sha(proof['report'])==proof['report_sha256'];rows.append(dict(input=full,sha256=digest,status='REUSED_CACHED_INPUT_ISA',proof=proof));continue
  obj=B/(digest+'.o');obj.write_bytes(payload);report=O/(digest+'-input.json');cmd=['python3',str(auditor),str(obj),str(report)];r=subprocess.run(cmd,capture_output=True,text=True);report.with_suffix('.log').write_text(r.stdout+r.stderr);assert r.returncode==0,(full,r.stderr)
  result=json.loads(report.read_text());assert not result['prohibited']and not result['observed_sme_sve'];proof=dict(report=str(report),report_sha256=sha(report),decoded_words=result['decoded_words'],auditor_sha256=sha(auditor));cache[digest]=proof;cachepath.write_text(json.dumps(cache,indent=2));rows.append(dict(input=full,sha256=digest,status='PASS_INPUT_ONLY',proof=proof));print('PASS INPUT',member,digest[:8],flush=True)
# Cache remains reusable if E2 changes the map or selection. Only a stable map snapshot is summarized.
for p,h in candidates.items():assert sha(p)==h,('candidate changed while preparing',p)
assert sha(C/'switch.map')==map_hash,'map changed while preparing'
result=dict(task='T3331',status='INPUT_ONLY_FINAL_ELF_REQUIRED',reference_commit='466cf3c7',reference_verdict=str(R/'out/t3290/verdict.json'),reference_verdict_sha256=sha(R/'out/t3290/verdict.json'),reference_nro_sha256=v['nro_sha256'],excluded_intermediate_nro_sha256='40d64be4ab2fa6d615a639696dbafabee7993deff4382f5bcd2ed6bf7339d1a9',candidate_map_sha256=map_hash,candidate_inputs=candidates,baseline=base,rows=rows,limits=['No candidate ELF/NRO ISA verdict, no runtime review and no selection changes.','Input proofs reusable only by exact SHA256. Linked executable bytes and linker stubs must be audited against final ELF/map/NRO; input PASS alone cannot authorize candidate.'])
(O/'preparation.json').write_text(json.dumps(result,indent=2));print('PREPARED',len(rows),'objects/members;',len(cache),'cached new input hashes; FINAL ELF REQUIRED')
