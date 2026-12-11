"""Compose experimental T3537 F1 over exact T3264; accepted ASC risk P52/#882."""
import argparse,copy,difflib,hashlib,json,os,shlex,shutil,subprocess,tempfile
from pathlib import Path
R=Path('/mnt/v/masseffect/me1-sw2');W=Path(__file__).resolve().parents[2];O=R/'out/t3540';B=Path('/mnt/v/masseffect/build/t3540');TC='/opt/devkitpro/devkitA64/bin/aarch64-none-elf-';O.mkdir(exist_ok=True)
def sha(p):return hashlib.file_digest(Path(p).open('rb'),'sha256').hexdigest()
def load(p):return json.loads(Path(p).read_text())
def save(n,d):(O/n).write_text(json.dumps(d,indent=2))
def run(cmd,name):
 p=subprocess.run(list(map(str,cmd)),capture_output=True,text=True);(O/name).write_text(p.stdout+p.stderr);assert p.returncode==0,(name,p.stderr[-2000:]);return p.stdout
p=argparse.ArgumentParser();p.add_argument('--backend-object',type=Path);p.add_argument('--backend-receipt',type=Path);p.add_argument('--execute',action='store_true');a=p.parse_args()
base=load(R/'out/t3264/link-selection.json');oldarchive=Path(base['archive']['archive']);critical=['runtime_lift.o','lift_overlay.o','lift_session.o','lift_autobench.o','lift_off_bench.o','lift_capture_exit.o','lift_capture_context.o','r0v3_capture.o'];retained={k:v for k,v in base['selected']['switch'].items()if Path(k).name in critical};assert len(retained)==8
risk='P52/#882 accepts experimental isolated removal of present WaitGpuIdle without demonstrated ASC producer closure. T3519 counterexample remains unresolved; no positive saving or correctness claim.'
save('composition-plan.json',dict(task='T3540',status='WAITING_T3537_OBJECT' if not a.backend_object else 'INPUT_SUPPLIED_NOT_YET_LINKED',base='out/t3264/link-selection.json',base_sha256=sha(R/'out/t3264/link-selection.json'),retained_autonomous_objects=retained,delta_allowed=['backend.cpp.o only'],risk=risk,configuration='Menu diagnostic OFF and /switch/me1-r0v3.cfg absent during performance; see T3532',autonomous='Exact control objects: 100 s, visible progress, persistence and launcher exit',output_nro='out/t3540/T3540-F1-EXPERIMENTAL-ME1.nro',review='PENDING',ISA='PENDING',FTP='FORBIDDEN_UNTIL_REVIEW_AND_ISA'))
if not a.execute:print('PREPARED; waiting T3537 object/receipt; no link');raise SystemExit(0)
assert a.backend_object and a.backend_receipt,'Need exact E3 T3537 object and compile receipt'
assert not (O/'link.log').exists() and not (B/'switch.elf').exists(),'No overwrite of link evidence'
assert shutil.disk_usage('/mnt/c').free>40*1024**3 and shutil.disk_usage('/mnt/v').free>40*1024**3
rec=load(a.backend_receipt);assert rec['compile_returncode']==0 and sha(a.backend_object)==rec['object']['sha256']
rr=copy.deepcopy(rec);digest=rr.pop('receipt_digest_sha256');assert hashlib.sha256(json.dumps(rr,sort_keys=True,separators=(',',':'),ensure_ascii=False).encode()).hexdigest()==digest
# One isolated source change; all dependency header bytes must match the selected F4 backend.
oldrec=load(base['archive']['backend']['receipt']);oldheaders={x['git_path']:x['sha256_before']for x in oldrec['headers']};newheaders={x['git_path']:x['sha256_before']for x in rec['headers']};assert newheaders==oldheaders,'Changed header dependency set is outside isolated backend delta'
G=['git','--git-dir='+str(R/'.git')]
specs=sorted({x['commit']+':'+x['git_path'] for x in rec['sources']+rec['headers']})
batch=subprocess.check_output(G+['cat-file','--batch'],input=('\n'.join(specs)+'\n').encode());offset=0;blobs={}
for spec in specs:
 end=batch.index(b'\n',offset);header=batch[offset:end].split();assert header[1]==b'blob';size=int(header[2]);offset=end+1;blobs[spec]=hashlib.sha256(batch[offset:offset+size]).hexdigest();offset+=size+1
del batch
for x in rec['sources']+rec['headers']:
 assert x['sha256_before']==x['sha256_after']==x['git_blob_sha256']
 assert blobs[x['commit']+':'+x['git_path']]==x['sha256_before']
assert len(rec['sources'])==1 and rec['sources'][0]['git_path']=='renderer/base133/layers/01/backend.cpp'
src=rec['sources'][0];candidate=subprocess.check_output(G+['show',src['commit']+':'+src['git_path']]).decode();before=subprocess.check_output(G+['show','a4bee97:'+src['git_path']]).decode()
(O/'backend-delta.patch').write_text(''.join(difflib.unified_diff(before.splitlines(True),candidate.splitlines(True),fromfile='F4/backend.cpp',tofile='T3537/backend.cpp')))
# E3 source must be inspected against this isolated-delta gate before execution.
before_wait='c.wait_pending(measurement);measurement.WaitGpu([&]{c.gpu->WaitGpuIdle();});measurement.stage=4;'
after_wait='c.wait_pending(measurement);/* T3537/#882 experimental: global present CP drain omitted; ASC risk accepted. */measurement.stage=4;'
assert before.count(before_wait)==1 and before.replace(before_wait,after_wait)==candidate,'Unexpected source delta beyond isolated experimental drain removal'
symbols=run([TC+'nm',a.backend_object],'backend-contract-symbols.txt')
for n in ['lift_capture_present_trace_adopt','lift_vc_present_mark','lift_vc_present_close','lift_vc_present_boundary','lift_vc_present_snapshot','lift_capture_exit_presented_revision']:assert n in symbols,n
for path,h in base['selected']['switch'].items():assert sha(path)==h,path
assert sha(oldarchive)==base['archive']['archive_sha256'];archive=O/'libvideocore-t3540.a';shutil.copyfile(oldarchive,archive)
with tempfile.TemporaryDirectory(prefix='t3540-') as td:
 f=Path(td)/'backend.cpp.o';shutil.copyfile(a.backend_object,f);run([TC+'ar','rcs',archive,f],'archive.log')
members=run([TC+'ar','t',archive],'archive-members.txt').splitlines();assert members==subprocess.check_output([TC+'ar','t',oldarchive],text=True).splitlines()
def hashes(path):
 raw=Path(path).read_bytes();assert raw[:8]==b'!<arch>\n';pos=8;out=[]
 while pos<len(raw):
  header=raw[pos:pos+60];assert header[58:60]==b'`\n';name=header[:16].decode().strip();size=int(header[48:58]);pos+=60
  if name not in ['/','//','/SYM64/']:out.append(hashlib.sha256(raw[pos:pos+size]).hexdigest())
  pos+=size+size%2
 assert len(out)==len(members);return dict(zip(members,out))
x=hashes(oldarchive);y=hashes(archive);changed=[m for m in members if x[m]!=y[m]];assert changed==['backend.cpp.o'] and y['backend.cpp.o']==sha(a.backend_object)
d=copy.deepcopy(base);del d['selected']['switch'][str(oldarchive)];d['selected']['switch'][str(archive)]=sha(archive)
row=dict(member='backend.cpp.o',path=str(a.backend_object),sha256=sha(a.backend_object),receipt=str(a.backend_receipt),receipt_sha256=sha(a.backend_receipt),source_commit=src['commit'])
cmd=[str(archive)if c==str(oldarchive)else c for c in d['commands']['switch']];cmd[cmd.index('-o')+1]=str(B/'switch.elf');cmd=[('-Wl,-Map,'+str(B/'switch.map')if c.startswith('-Wl,-Map,')else c)for c in cmd]
d.update(task='T3540',source_commit=subprocess.check_output(G+['rev-parse','integration/me1'],text=True).strip(),commands={'switch':cmd},archive=dict(archive=str(archive),archive_sha256=sha(archive),base_archive=str(oldarchive),backend=row),objects=base['objects']+[row],base_selection_sha256=sha(R/'out/t3264/link-selection.json'),retained_autonomous_objects=retained,risk=risk)
d['base_backend_source_receipts']=d.pop('backend_retained_exact_source');save('link-selection.json',d);B.mkdir(parents=True,exist_ok=True);(O/'run-link.sh').write_text('#!/bin/sh\nset -eu\n'+shlex.join(cmd)+'\n');os.environ.update(load(R/'out/t2438-f4-switch/link-command.json')['env']);run(['sh',O/'run-link.sh'],'link.log')
s=(W/'scripts/t3232/package.py').read_text().replace('t3232','t3540').replace('T3158-T3232-ME1.nro','T3540-F1-EXPERIMENTAL-ME1.nro');exec(compile(s,'package','exec'),dict(__file__=str(W/'scripts/t3540/compose.py')))
save('isolation.json',dict(base='T3264',base_selection_sha256=sha(R/'out/t3264/link-selection.json'),changed_archive_members=changed,retained_autonomous_objects=retained,risk=risk,nro_sha256=sha(O/'T3540-F1-EXPERIMENTAL-ME1.nro'),selection_sha256=sha(O/'link-selection.json'),review='PENDING',ISA='PENDING',FTP='FORBIDDEN_UNTIL_REVIEW_AND_ISA',provenance='New backend compile receipt verified; inherited objects conserved by hash, no global source-to-object PASS'))
run(['python3',W/'scripts/t3540/autonomous.py'],'autonomous.log')
print('LINKED FOR REVIEW/ISA',sha(O/'T3540-F1-EXPERIMENTAL-ME1.nro'))
