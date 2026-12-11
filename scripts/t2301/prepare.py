"""Bind registry correction/menu to real60s bank; no new activation or compilation."""
from pathlib import Path
import subprocess,json,hashlib,re,shutil
R=Path('/mnt/v/masseffect/me1-sw2');W=R/'out/wt-e2-fixed';O=R/'out/t2301-registry-diagnostic';P=R/'out/t2290-native-registry';O.mkdir(exist_ok=True)
read=lambda p:json.loads(Path(p).read_text());sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
G=['git','--git-dir='+str(R/'.git')];head=subprocess.check_output(G+['rev-parse','e2/t2301-registry-diagnostic'],text=True).strip();blob=lambda ref,p:subprocess.check_output(G+['show',ref+':'+p]);base='1f653dabe56586065005bc3a778d85a79a83cdb6'
m=read(P/'delivery-manifest.json');assert m['commit']=='dfbb9d8cc9e0dff3e52bd5d1fc0f3a0dd98318dc'
for key in ['bank','target','archive']:assert sha(m[key]['path'])==m[key]['sha256']
bank=read(m['bank']['path']);assert bank['source_blobs_match'] and bank['stale_queries']==0 and bank['records']==147230
for gp,h in bank['source_hashes'].items():assert hashlib.sha256(blob(head,gp)).hexdigest()==h,gp
capture=P/'capture-v3';assert sha(capture/'trace-abi2.bin')==bank['export_sha256'] and sha(capture/'trace-abi2.json')==bank['metadata_sha256'];c=read(capture/'trace-abi2.json');assert c['window']['end_ns']-c['window']['start_ns']>=60000000000 and c['persistence_verified'] and c['status'][5]==0 and c['status'][10]==1 and c['persisted_records']==bank['records']
backend=blob(base,'renderer/base133/layers/01/backend.cpp').decode();api='#include "t2217_trace.h"\n'+backend[backend.index('extern "C" uint64_t t2217_trace_status'):];assert hashlib.sha256(api.encode()).hexdigest()==bank['backend_api_excerpt_sha256']
header='runtime/switch/source/lift_runtime_trace.h';strip=lambda b:re.sub(rb'\s+',b'',re.sub(rb'/\*.*?\*/',b'',b,flags=re.S));assert strip(blob(base,header))==strip(blob(head,header))
selected=[]
for x in m['changed_objects']:
 assert x['mode']==1 and sha(x['path'])==x['sha256'] and sha(x['receipt'])==x['receipt_sha256'];rec=read(x['receipt']);assert rec['compile_returncode']==0 and rec['object']['sha256']==x['sha256'];assert '-DLIFT_RUNTIME_TRACE=1' in rec['command'] and '-DT2217_TRACE=1' in rec['command']
 for y in rec['sources']+rec['headers']:
  assert y['git_blob_sha256']==y['sha256_before']==y['sha256_after']==hashlib.sha256(blob(head,y['git_path'])).hexdigest()
 nm=subprocess.check_output(['/opt/devkitpro/devkitA64/bin/aarch64-none-elf-nm','-u',x['path']],text=True);assert 'svcGetThreadList' not in nm and 'svcGetDebug' not in nm
 name=x['name'].replace('-1.o','.o');selected.append(dict(member=name,path=x['path'],sha256=x['sha256'],receipt=x['receipt'],receipt_sha256=x['receipt_sha256']))
menu=read(W/'metadata/tasks/T2283/verification.json')['menu_object'];assert sha(menu['path'])==menu['sha256'] and sha(menu['receipt'])==menu['receipt_sha256'];selected.append(dict(member='lift_overlay.o',**{k:menu[k] for k in ['path','sha256','receipt','receipt_sha256']}));assert {x['member'] for x in selected}=={'lift_sync.o','lift_trace_capture.o','lift_overlay.o'}
assert blob(head,'runtime/switch/source/lift_overlay.c')==blob('9be953ea','runtime/switch/source/lift_overlay.c')
expected={'runtime/switch/source/lift_overlay.c',*m['runtime_sources']};assert set(subprocess.check_output(G+['diff','--name-only',base,head,'--','runtime/switch/source'],text=True).splitlines())==expected
text=blob(head,'runtime/switch/source/lift_native_registry.inc');assert b'svcGetThreadList' not in text and b'svcGetDebug' not in text and b'envIsSyscallHinted' not in text
r=dict(task='T2301',status='PASS_REGISTRY_MENU_BANK_BINDING_READY_TO_LINK',base_commit=base,source_commit=head,objects=selected,complete=True,ABI_header_change='Only comment, byte equality after removing block comments; no layout/signature change for retained consumers.',activation_bank=dict(receipt=m['bank'],status=bank['status'],duration_ns=c['window']['end_ns']-c['window']['start_ns'],records=bank['records'],source_hashes=bank['source_hashes'],backend_api_excerpt_sha256=bank['backend_api_excerpt_sha256'],export_sha256=bank['export_sha256'],metadata_sha256=bank['metadata_sha256'],limits=bank['limits']),configuration=dict(LIFT_RUNTIME_TRACE=1,T2217_TRACE=1,profiler='Old profiler OFF',interval=0),limits=['Registry-observed native lifetimes only, not process-wide enumeration.','Bank is real Linux CPU/pthreads exercising production Switch registry branch; guest slot producer not instantiated, no Horizon permission or physical performance acceptance.','No bindings/F3 input admitted.'])
(O/'objects.json').write_text(json.dumps(r,indent=2)+'\n');(O/'readiness.json').write_text(json.dumps(r,indent=2)+'\n');print('PASS3 selected objects; source-to-bank correspondence real60s; no debug census SVC')
