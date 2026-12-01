import json,hashlib,datetime,shutil,subprocess
from pathlib import Path
ROOT=Path('V:/masseffect/me1-sw2');OUT=ROOT/'out/variant-C-profiler-only'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def ev(p):return dict(path=p.relative_to(ROOT).as_posix(),sha256=sha(p),bytes=p.stat().st_size)
def ar(p):
 b=p.read_bytes();assert b[:8]==b'!<arch>\n';i=8;names=b'';out={}
 while i<len(b):
  h=b[i:i+60];n=int(h[48:58]);name=h[:16].decode().strip();data=b[i+60:i+60+n];i+=60+n+n%2
  if name=='//':names=data;continue
  if name=='/':continue
  if name.startswith('/') and name[1:].isdigit():name=names[int(name[1:]):].split(b'/\n',1)[0].decode()
  else:name=name.rstrip('/')
  out[name]=hashlib.sha256(data).hexdigest()
 return out
r=json.loads((OUT/'compose-recipe.json').read_text());base=ROOT/r['profiler_archive']['base']['path'];new=OUT/'libguest_profiler_switch.a';bm,cm=ar(base),ar(new);changed={k:dict(base=bm[k],C=cm[k]) for k in bm if bm[k]!=cm[k]};assert set(changed)=={'profiler.c.o','switch_capture.c.o'};assert set(bm)==set(cm)
receipts=[]
for n in ['profiler','switch_capture']:
 p=OUT/(n+'-compile-receipt.json');d=json.loads(p.read_text());assert d['compile_returncode']==0
 digest=d.pop('receipt_digest_sha256');assert digest==hashlib.sha256(json.dumps(d,sort_keys=True,separators=(',',':'),ensure_ascii=True).encode()).hexdigest()
 for h in d['headers']+d['sources']:assert h['git_blob_sha256']==h['sha256_before']==h['sha256_after']
 assert sha(OUT/d['object']['name'])==d['object']['sha256']==cm[d['object']['name']]
 receipts.append(ev(p))
checks=dict(task='T1729 (resto del profiler)',host_tests='PASS',cases=['normal bind, concurrent conflict and original owner preservation','deactivation and rebind increments generation','trace snapshot cap and bounded 512 entries','first fatal logs once; preceding START preserves reason and emits no fatal trace','writer emits bind trace','base/C mark rejects inactive and zero timestamp, accepts first valid mark and rejects pending mark','base/C status mapping including unknown state','six excluded function bodies exactly equal: mark,status,sample,init,principal,stop'],test_script='scripts/t1729/test.py',test_script_sha256=sha(Path('scripts/t1729/test.py')),host_stubs='OS threading/clock and driver stubbed for switch_capture host unit; bind conflict uses actual pthreads and profiler.c',physical_validation=False,changed_members=changed,unchanged_members={k:v for k,v in bm.items() if k not in changed},source_compile_receipts=receipts)
(OUT/'checks.json').write_text(json.dumps(checks,indent=2)+'\n')
r.update(task='T1729 (resto del profiler)',ready=True,status='PARTIAL_DIAGNOSTIC_OBJECTS_ONLY',source_commit=json.loads((OUT/'profiler-compile-receipt.json').read_text())['sources'][0]['commit'],repository='/home/icasula/e1-spin-fastpath/src',branch='entrega/t1729-profiler-c',archive=dict(base=ev(base),path=new.relative_to(ROOT).as_posix(),sha256=sha(new),changed_members=list(changed),member_hashes=cm,preserved_members='capture.c.o and bridge.S.o conservados por hash, sin acreditar fuente-objeto'),runtime_replace={},compile_receipts=receipts,checks=ev(OUT/'checks.json'),link_status='NOT_LINKED',ISA='PENDING_ON_FINAL_LINK',review='PENDING',combine_variants=False,objects_recompiled=2,operations=dict(compilation=True,link=False,ftp=False),pending=['Review/ISA before any later delivery','Clean link/check_nro only when authorized','Physical validation not performed'],disk_free_bytes={d:shutil.disk_usage(d+':/').free for d in ['C','V']},timestamp_utc=datetime.datetime.now(datetime.timezone.utc).isoformat())
r['planned_changes'][0]['selection']='SELECTED profiler.c.o compiled from frozen T1729 source; valid compile_wrapper receipt'
r['planned_changes'][1].update(separation_required=False,output_object='out/variant-C-profiler-only/switch_capture.c.o',output_sha256=cm['switch_capture.c.o'])
r['comparison_sources']=r.pop('sources')
r['sources']=[]
for filename in ['profiler.c','profiler.h','switch_capture.c','capture.h','driver_profile.h']:
 dest=OUT/'sources/C'/filename;dest.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(Path('scripts/t1729/sources')/filename,dest);r['sources'].append(dict(**ev(dest),git_path='scripts/t1729/sources/'+filename,commit=r['source_commit']))
r['global_provenance']='PARTIAL_DIAGNOSTIC; new members compile_wrapper accredited; inherited members/runtime/corpus conserved by hash only'
(OUT/'compose-recipe.json').write_text(json.dumps(r,indent=2)+'\n');print(json.dumps(dict(ready=True,archive_sha256=sha(new),changed_members=changed,disk_free_bytes=r['disk_free_bytes'])))
