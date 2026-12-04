"""Bind the approved NRO bytes and kept HUD/closure inputs to the final executable map."""
from pathlib import Path
import hashlib,json,re,struct,subprocess,sys
R=Path('/mnt/v/masseffect/me1-sw2');C=R/'out/t3232';O=R/'out/t3237';O.mkdir(exist_ok=True);EXPECTED='6aa0dcba25e0b43d13c5fc94bda47e8355467a3472d1f1ed43674b5450fcb0e3';sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest();G=['git','--git-dir='+str(R/'.git')]
nro=C/'T3158-T3232-ME1.nro';assert sha(nro)==EXPECTED,'Approved NRO bytes differ before bank'
d=json.loads((C/'delivery.json').read_text());assert d['status']=='PASS_LINK_AND_CHECK_NRO_STRUCTURE'
for row in d['files']:assert sha(row['path'])==row['sha256'],row['path']
selection=json.loads((C/'link-selection.json').read_text());selected=selection['selected']['switch'];archive=selection['archive'];backend=archive['backend'];raw=(C/'switch-nx2.elf').read_bytes();assert raw[:6]==b'\x7fELF\x02\x01';phoff=struct.unpack_from('<Q',raw,32)[0];ents,n=struct.unpack_from('<HH',raw,54);loads=[]
for i in range(n):
 p=struct.unpack_from('<IIQQQQQQ',raw,phoff+i*ents)
 if p[0]==1 and p[1]&1:loads.append((p[3],p[3]+p[5]))
text=(C/'switch.map').read_text();lines=text.splitlines();start=next(i for i,l in enumerate(lines)if 'Linker script and memory map'in l);kept={};section=''
for line in lines[start:]:
 m=re.match(r'^\s+(\.[^\s]+)(?:\s|$)',line)
 if m:section=m[1]
 m=re.search(r'(0x[0-9a-f]+)\s+(0x[0-9a-f]+)\s+(.+?)\s*$',line)
 if m and section.startswith('.text'):
  address,size=int(m[1],16),int(m[2],16)
  if size and any(a<=address and address+size<=b for a,b in loads):kept.setdefault(m[3],[]).append(dict(section=section,address=address,bytes=size))
assert sha(archive['archive'])==archive['archive_sha256']==selected[archive['archive']]
assert lines.count('LOAD '+archive['archive'])==1
member=subprocess.check_output(['/opt/devkitpro/devkitA64/bin/aarch64-none-elf-ar','p',archive['archive'],'backend.cpp.o']);assert hashlib.sha256(member).hexdigest()==backend['sha256']==sha(backend['path'])
critical=['r0v3_capture.o','lift_overlay.o','lift_capture_exit.o','lift_capture_context.o','t3161_joint.o','t3187_frame.o','runtime_lift.o','lift_session.o','lift_nro_io.o'];by_name={r['member']:r for r in selection['objects']};rows=[dict(backend,origin=archive['archive']+'(backend.cpp.o)')]+[dict(by_name[name],origin=by_name[name]['path'])for name in critical];bound=[];cache={}
relevant={'t8_fps_hud.h','t8_hud_measurements.h','t3059_present.h','lift_capture_exit.h','lift_joint_capture.h','lift_frame_accounting.h','t3187_ledger.h','t3018_profile.h','t3039_sample.h'}
for row in rows:
 assert sha(row['path'])==row['sha256']and sha(row['receipt'])==row['receipt_sha256'];rec=json.loads(Path(row['receipt']).read_text());assert rec['compile_returncode']==0
 if row['member']!='backend.cpp.o':assert selected[row['path']]==row['sha256']and lines.count('LOAD '+row['path'])==1
 assert row['origin']in kept,'Object has no kept executable map spans: '+row['origin']
 sources=[];headers=[]
 for dependency in rec['sources']+rec['headers']:
  assert dependency['sha256_before']==dependency['sha256_after']==dependency['git_blob_sha256']
  if dependency not in rec['sources']and Path(dependency['git_path']).name not in relevant:continue
  key=(dependency['commit'],dependency['git_path'])
  if key not in cache:cache[key]=subprocess.check_output(G+['show',key[0]+':'+key[1]])
  assert hashlib.sha256(cache[key]).hexdigest()==dependency['sha256_after'];(sources if dependency in rec['sources']else headers).append(dict(path=key[1],commit=key[0],sha256=dependency['sha256_after']))
 bound.append(dict(member=row['member'],path=row['path'],sha256=row['sha256'],receipt=row['receipt'],receipt_sha256=row['receipt_sha256'],map_origin=row['origin'],kept_executable_spans=kept[row['origin']],sources=sources,relevant_headers=headers))
files={str(C/name):sha(C/name)for name in ['T3158-T3232-ME1.nro','switch-nx2.elf','switch.map','link-selection.json']};files.update({r['path']:r['sha256']for r in rows});files[archive['archive']]=archive['archive_sha256']
result=dict(task='T3237',status='PASS_APPROVED_BYTES_MAP_OBJECTS_AND_SOURCE_BINDING',nro=str(nro),nro_sha256=EXPECTED,files=files,objects=bound,scope='Exact selected inputs, archive backend member, generated compiler receipts and pinned source/HUD headers; nonzero kept text spans verified inside final ELF executable LOAD ranges. No NRO execution claim.')
if '--after'in sys.argv:
 before=json.loads((O/'candidate-binding.json').read_text());assert before['files']==files;(O/'candidate-binding-after.json').write_text(json.dumps(result,indent=2));print('PASS approved candidate unchanged after bank')
else:(O/'candidate-binding.json').write_text(json.dumps(result,indent=2));print('PASS approved bytes/map/10 HUD and close inputs',EXPECTED)
