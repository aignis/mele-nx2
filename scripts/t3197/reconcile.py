"""Read-only buffer_cache object provenance and exact pending combination recipe."""
import hashlib,json,subprocess,re
from pathlib import Path
R=Path('/mnt/v/masseffect/me1-sw2');O=R/'out/t3197';O.mkdir(exist_ok=True);name='src__video_core__buffer_cache__buffer_cache.cpp.o';G=['git','--git-dir='+str(R/'.git')];sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
objects={};receipts={}
for task in ('t3169','t3183-build'):
 obj=R/'out'/task/name;p=Path(str(obj)+'.receipt.json');r=json.loads(p.read_text());assert sha(obj)==r['object']['sha256'];assert r['compile_returncode']==0
 for row in r['sources']+r['headers']:
  assert row['sha256_before']==row['sha256_after'],row['local_path']
  if row['origin']=='git':
   blob=subprocess.check_output(G+['show',row['commit']+':'+row['git_path']]);assert hashlib.sha256(blob).hexdigest()==row['git_blob_sha256']==row['sha256_before']
 nm=subprocess.check_output(['/opt/devkitpro/devkitA64/bin/aarch64-none-elf-nm','-S','-C',str(obj)],text=True)
 objects[task]=dict(path=str(obj),sha256=sha(obj),receipt=str(p),receipt_sha256=sha(p),source=r['sources'],toolchain=r['toolchain'],snapshots_symbols=[l for l in nm.splitlines() if 'Profile::snapshots' in l]);receipts[task]=r
A,B=(receipts[t] for t in ('t3169','t3183-build'));assert A['sources'][0]['git_blob_sha256']==B['sources'][0]['git_blob_sha256'];assert A['toolchain']==B['toolchain']
ha={h['git_path']:h for h in A['headers'] if h['origin']=='git'};hb={h['git_path']:h for h in B['headers'] if h['origin']=='git'}
changed=[dict(path=k,T3169=ha[k],E1=hb[k]) for k in sorted(ha.keys()&hb.keys()) if ha[k]['git_blob_sha256']!=hb[k]['git_blob_sha256']]
contract=json.loads((R/'out/t3177/handoff.json').read_text())['contract']['headers']
for k in ('renderer/base133/layers/01/t8_frame_profile.h','renderer/base133/layers/01/lift_vc_profile.h'):assert hb[k]['git_blob_sha256']==contract[k] and ha[k]['git_blob_sha256']!=contract[k]
replace=['renderer/base133/layers/01/t3157_accounting.h','renderer/base133/layers/01/t351_host_import.h'];newroot='/tmp/me1-build/t3197-combined/source';oldroot='/tmp/me1-build/t3183-switch/source';command=[arg.replace('/tmp/me1-build/t3183-switch','/tmp/me1-build/t3197-combined') for arg in B['command']]
for i,arg in enumerate(command):
 if i and command[i-1]=='-o':command[i]='/tmp/me1-build/t3197-combined/objects/'+name
sources=[]
for row in B['sources']+B['headers']:
 chosen=ha[row['git_path']] if row.get('git_path') in replace else row
 sources.append(dict(chosen,planned_local_path=row['local_path'].replace(oldroot,newroot)))
flags=lambda r:[a for a in r['command'] if a.startswith(('-D','-O','-std=','-mcpu=','-mtp=','-fPIE','-ffunction-sections','-fdata-sections'))]
result=dict(task='T3197',status='NEITHER_OBJECT_COMBINES_BOTH_REBUILD_REQUIRED',objects=objects,same_cpp=True,changed_headers=changed,option_comparison=dict(T3169=flags(A),E1=flags(B),same_toolchain=True,include_order='Use E1 context exactly; source roots and header-overlay paths differ in T3169, so do not substitute that object'),pending_rebuild=dict(base_source_commit=B['sources'][0]['commit'],overrides={k:ha[k] for k in replace},command=command,input_manifest=sources,expected_snapshots_contract='out/t3177/handoff.json',output_sha256=None,requires='Commit combined source/header set; compile_with_receipt, dependency and object provenance check; ISA check before link'),link_gate='Do not select either current buffer_cache object for final combined link. No build performed.')
(O/'reconciliation.json').write_text(json.dumps(result,indent=2)+'\n');print(result['status']);print([(t,o['sha256']) for t,o in objects.items()]);print('four changed common Git headers; same cpp/compiler; pending E1 command plus two V2 overrides')

