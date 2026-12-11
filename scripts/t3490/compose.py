"""Compose only T3264 plus a coherent Blackbox archive; wait for compatible E3 backend."""
import argparse,hashlib,json,subprocess,shutil,shlex,os,tempfile
from pathlib import Path
R=Path('/mnt/v/masseffect/me1-sw2');W=Path(__file__).resolve().parents[2];O=R/'out/t3490';B=Path('/mnt/v/masseffect/build/t3490');O.mkdir(exist_ok=True)
G=['git','--git-dir='+str(R/'.git')];TC='/opt/devkitpro/devkitA64/bin/aarch64-none-elf-'
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def load(p):return json.loads(Path(p).read_text())
def save(n,x):(O/n).write_text(json.dumps(x,indent=2))
def run(cmd,name):
 p=subprocess.run(list(map(str,cmd)),capture_output=True,text=True);(O/name).write_text(p.stdout+p.stderr);assert p.returncode==0,(name,p.stderr[-2000:]);return p.stdout
p=argparse.ArgumentParser();p.add_argument('--backend-object');p.add_argument('--backend-receipt');p.add_argument('--execute',action='store_true');a=p.parse_args()
base=load(R/'out/t3264/link-selection.json');closure=load(R/'out/t3376/objects.json');delivery=load(R/'out/t3493/delivery.json');rows=[dict(x)for x in delivery['objects']if x['enabled']==1];assert len(rows)==13;assert {x['member'] for x in rows}==set(closure['consumer_closure'])
critical=['runtime_lift.o','lift_overlay.o','lift_session.o','lift_autobench.o','lift_off_bench.o','lift_capture_exit.o','lift_capture_context.o','r0v3_capture.o']
retained={path:h for path,h in base['selected']['switch'].items()if Path(path).name in critical};assert len(retained)==8
save('composition-plan.json',dict(task='T3490',status='WAITING_E3_COMPATIBLE_BACKEND'if not a.backend_object else 'BACKEND_SUPPLIED_NOT_YET_LINKED',base='out/t3264/link-selection.json',base_sha256=sha(R/'out/t3264/link-selection.json'),retained_autonomous_objects=retained,consumer_closure=closure['consumer_closure'],backend_requirements=['compile_with_receipt source/object identity','five guarded header hashes matching T3376 closure','five T3059 exported present functions retained','HUD presentation acknowledgement retained'],output_nro='out/t3490/T3490-BLACKBOX-AUTO-ME1.nro',forbidden_inputs=['T3457 objects','T3439 NRO as autonomous delivery']))
if not a.execute:
 print('PREPARED: exact T3264 selection, eight autonomous objects pinned; execution waits for E3 backend');raise SystemExit(0)
assert a.backend_object and a.backend_receipt,'E3 backend object and compile receipt required'
assert not (O/'link.log').exists() and not (B/'switch.elf').exists(),'No silent overwrite of existing link evidence'
assert shutil.disk_usage('/mnt/c').free>40*1024**3 and shutil.disk_usage('/mnt/v').free>40*1024**3
C=subprocess.check_output(G+['rev-parse','integration/me1'],text=True).strip();B.mkdir(parents=True,exist_ok=True)
backend=Path(a.backend_object);rp=Path(a.backend_receipt);rec=load(rp)
assert rec['compile_returncode']==0 and rec['object']['sha256']==sha(backend)
assert '-DT3367_BLACKBOX_GUARD=1' in rec['command']
assert not any(x.startswith(('-DT3363_','-DT3370_'))for x in rec['command'])
oldbackend=next(x for x in closure['objects']if x['member']=='backend.cpp.o' and x['enabled']==1);reference=load(oldbackend['receipt']);assert next(x for x in rows if x['member']=='backend.cpp.o')['sha256']==sha(backend)
family=['commands116.h','blackbox116.h','journal115.h','va1354.h','sparse1357.h']
for name in family:
 expected=next(x['sha256_before']for x in reference['headers']if Path(x.get('git_path','')).name==name)
 actual=next(x['sha256_before']for x in rec['headers']if Path(x.get('git_path','')).name==name)
 assert actual==expected,('incoherent guarded header',name)
# Verify each unique Git blob in one process, preserving SHA256 checks.
specs=sorted({x['commit']+':'+x['git_path'] for row in rows for x in load(row['receipt'])['sources']+load(row['receipt'])['headers']})
batch=subprocess.check_output(G+['cat-file','--batch'],input=('\n'.join(specs)+'\n').encode());offset=0;blobs={}
for spec in specs:
 end=batch.index(b'\n',offset);header=batch[offset:end].split();assert header[1]==b'blob';size=int(header[2]);offset=end+1;blobs[spec]=hashlib.sha256(batch[offset:offset+size]).hexdigest();offset+=size+1
del batch
proof=[]
for row in rows:
 if row['member']=='backend.cpp.o':
  row.update(path=str(backend),sha256=sha(backend),receipt=str(rp),receipt_sha256=sha(rp),source_commit=rec['sources'][0]['commit'],compatible_control_backend=True)
 rr=load(row['receipt']);assert sha(row['path'])==row['sha256'] and sha(row['receipt'])==row['receipt_sha256'];assert rr['object']['sha256']==row['sha256']
 digest=rr.pop('receipt_digest_sha256');assert hashlib.sha256(json.dumps(rr,sort_keys=True,separators=(',',':'),ensure_ascii=False).encode()).hexdigest()==digest
 for src in rr['sources']+rr['headers']:
  assert src['git_blob_sha256']==src['sha256_before']==src['sha256_after']
  assert blobs[src['commit']+':'+src['git_path']]==src['sha256_before']
 backend_headers={x['git_path']:x['sha256_before'] for x in rec['headers']}
 for h in rr['headers']:
  if h['git_path'] in backend_headers:assert h['sha256_before']==backend_headers[h['git_path']],('shared header mismatch',row['member'],h['git_path'])
 proof.append(dict(member=row['member'],sha256=row['sha256'],receipt_sha256=row['receipt_sha256']))
syms=run([TC+'nm',backend],'backend-contract-symbols.txt')
for name in ['lift_capture_present_trace_adopt','lift_vc_present_mark','lift_vc_present_close','lift_vc_present_boundary','lift_vc_present_snapshot','lift_capture_exit_presented_revision']:assert name in syms,name
for path,h in base['selected']['switch'].items():assert sha(path)==h,path
oldarchive=Path(base['archive']['archive']);archive=O/'libvideocore-t3490.a';
if not archive.exists() or sha(archive)!=sha(oldarchive):shutil.copyfile(oldarchive,archive)
with tempfile.TemporaryDirectory(prefix='t3490-')as td:
 for row in rows:shutil.copyfile(row['path'],Path(td)/row['member'])
 run([TC+'ar','rcs',archive,*[str(Path(td)/row['member'])for row in rows]],'archive.log')
members=run([TC+'ar','t',archive],'archive-members.txt').splitlines();assert members==subprocess.check_output([TC+'ar','t',str(oldarchive)],text=True).splitlines()
def archive_hashes(path):
 raw=Path(path).read_bytes();assert raw[:8]==b'!<arch>\n';pos=8;hashes=[]
 while pos<len(raw):
  header=raw[pos:pos+60];assert header[58:60]==b'`\n';name=header[:16].decode().strip();size=int(header[48:58]);pos+=60
  if name not in ['/', '//', '/SYM64/']:hashes.append(hashlib.sha256(raw[pos:pos+size]).hexdigest())
  pos+=size+(size%2)
 assert len(hashes)==len(members)
 return dict(zip(members,hashes))
oldhash=archive_hashes(oldarchive);newhash=archive_hashes(archive);changed=[m for m in members if oldhash[m]!=newhash[m]]
for row in rows:assert newhash[row['member']]==row['sha256']
assert set(changed)<=set(closure['consumer_closure'])
d=base;d['base_backend_source_receipts']=d.pop('backend_retained_exact_source',[]);del d['selected']['switch'][str(oldarchive)];d['selected']['switch'][str(archive)]=sha(archive)
assert all(d['selected']['switch'][path]==h for path,h in retained.items())
cmd=[str(archive)if x==str(oldarchive)else x for x in d['commands']['switch']];cmd[cmd.index('-o')+1]=str(B/'switch.elf');cmd=[('-Wl,-Map,'+str(B/'switch.map')if x.startswith('-Wl,-Map,')else x)for x in cmd]
d.update(task='T3490',source_commit=C,commands={'switch':cmd},archive=dict(archive=str(archive),archive_sha256=sha(archive),base_archive=str(oldarchive),backend=next(x for x in rows if x['member']=='backend.cpp.o')),objects=base['objects']+rows,base_selection_sha256=sha(R/'out/t3264/link-selection.json'),blackbox_consumers=rows,retained_autonomous_objects=retained,backend_delivery=dict(path='out/t3493/delivery.json',sha256=sha(R/'out/t3493/delivery.json'),commit='ba0b2b31eebd79f7d0abc5c610c645abd9fd3f6f'))
save('link-selection.json',d);(O/'run-link.sh').write_text('#!/bin/sh\nset -eu\n'+shlex.join(cmd)+'\n');os.environ.update(load(R/'out/t2438-f4-switch/link-command.json')['env']);run(['sh',O/'run-link.sh'],'link.log')
s=(W/'scripts/t3232/package.py').read_text().replace('t3232','t3490').replace('T3158-T3232-ME1.nro','T3490-BLACKBOX-AUTO-ME1.nro');exec(compile(s,'package','exec'),dict(__file__=str(W/'scripts/t3490/compose.py')))
save('isolation.json',dict(base='T3264',base_selection_sha256=sha(R/'out/t3264/link-selection.json'),changed_archive_members=changed,consumer_proof=proof,retained_autonomous_objects=retained,nro_sha256=sha(O/'T3490-BLACKBOX-AUTO-ME1.nro'),selection_sha256=sha(O/'link-selection.json'),review='PENDING',ISA='PENDING',limits=['Inherited control routes by object identity; no new physical validation or performance acceptance','No T3457 objects or FTP']))
print('LINKED FOR INCREMENTAL REVIEW/ISA',sha(O/'T3490-BLACKBOX-AUTO-ME1.nro'),sha(O/'link-selection.json'))
