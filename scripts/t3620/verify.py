"""Verify E2 replacement objects and final ELF membership without composing anything."""
import pathlib,subprocess,hashlib,json,sys
O=pathlib.Path(sys.argv[1]);nm='/opt/devkitpro/devkitA64/bin/aarch64-none-elf-nm'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
rows=[]
for p in O.glob('*.o.receipt.json'):
 x=json.loads(p.read_text());obj=O/x['object']['name'];assert sha(obj)==x['object']['sha256']
 for rec in x['sources']+x['headers']:assert rec['sha256_before']==rec['sha256_after']==rec['git_blob_sha256']
 assert x['compile_returncode']==0;rows.append({'object':obj.name,'sha256':sha(obj),'commit':x['sources'][0]['commit']})
syms={p.name:subprocess.check_output([nm,'-C',str(p)],text=True) for p in O.glob('*.o')}
assert ' U lift_async_present_handoff' in syms['backend.cpp.o']
assert ' T lift_vc_is_cp_thread' in syms['backend.cpp.o']
assert ' U lift_async_present_result' in syms['lift_videocore_bridge.o']
assert ' U lift_async_present_submit' in syms['lift_videoout.o']
assert ' T lift_async_present_submit' in syms['lift_async_present_on.o']
if len(sys.argv)>2:
 s=subprocess.check_output([nm,'-C',sys.argv[2]],text=True)
 for n in ['lift_async_present_submit','lift_async_present_handoff','lift_vc_is_cp_thread']:assert sum(l.endswith(' T '+n) for l in s.splitlines())==1
 print('PASS final ELF symbol uniqueness; link map must additionally select the ON object hash, not OFF')
(O/'verification.json').write_text(json.dumps({'status':'PASS_CHANGED_OBJECTS_ONLY','objects':rows,'limits':'No final ELF supplied unless second argument; no global provenance PASS'},indent=2));print('PASS hashes, Git blobs, receipts and cross-object calls',len(rows))

# Existing pinned input ISA auditor. Final relocated ISA remains E2's link gate.
audit=O.parent/'133-savedata-names-isa/audit.py'
assert sha(audit)=='0c40c3f946e7d863f2bb951fa408d0171466e9a19cee81f743f4b6405913984c'
for obj in O.glob('*.o'):
 target=O/(obj.name+'.isa.json');p=subprocess.run(['python3',str(audit),str(obj),str(target)],capture_output=True,text=True)
 (O/(obj.name+'.isa.log')).write_text(p.stdout+p.stderr);assert p.returncode==0
 x=json.loads(target.read_text());assert not x['prohibited'] and not x['observed_sme_sve']

assert len(rows)==6
rec=json.loads((O/'backend.cpp.o.receipt.json').read_text());source_commit=rec['sources'][0]['commit']
for p in O.glob('*.o.receipt.json'):
 x=json.loads(p.read_text());assert {e['commit'] for e in x['sources']+x['headers']}=={source_commit},p
s=syms['backend.cpp.o'];assert sum(l.endswith(' T lift_vc_presentation_snapshot') for l in s.splitlines())==1
sized=subprocess.check_output([nm,'-C','-S',str(O/'backend.cpp.o')],text=True)
snaps=[l for l in sized.splitlines() if l.endswith(' T8::Profile::snapshots')];assert len(snaps)==1 and int(snaps[0].split()[1],16)==0x480
assert json.loads((O/'result.json').read_text())['backend_exact_control_plus_hooks']
base=json.loads((O.parent/'t3613/CONTROL/link-selection.json').read_text())
archive=next(pathlib.Path(p) for p in base['selected']['switch'] if p.endswith('.a') and 'videocore' in p)
assert sha(archive)==base['selected']['switch'][str(archive)]
control_backend=json.loads((O.parent/'t3602/objects/backend.cpp.o.receipt.json').read_text())
shared={e['git_path']:e['git_blob_sha256'] for e in control_backend['headers'] if e['git_path'].endswith(('t8_frame_profile.h','lift_vc_profile.h'))}
for gp,h in shared.items():assert next(e['git_blob_sha256'] for e in rec['headers'] if e['git_path']==gp)==h
# Actual archive consumer sizes; inherited members remain selected by their original hash.
a=subprocess.check_output([nm,'-A','-C','-S',str(archive)],text=True,stderr=subprocess.DEVNULL)
consumers=[l for l in a.splitlines() if l.endswith(' T8::Profile::snapshots')];assert consumers and all(int(l.split()[-3],16)==0x480 for l in consumers),consumers
provider=[l for l in a.splitlines() if l.endswith(' T lift_vc_presentation_snapshot')];assert len(provider)==1
retained={p:h for p,h in base['selected']['switch'].items() if p.endswith('.o') and any(v in p for v in ['t3161','profile_integration','t3187'])}
for p,h in retained.items():assert sha(pathlib.Path(p))==h
(O/'consumer-closure.json').write_text(json.dumps(dict(base_archive=str(archive),sha256=sha(archive),snapshot_consumers=consumers,base_provider=provider,shared_abi_headers=shared,unchanged_direct_consumers=retained,abi_bytes=0x480,scope='No shared ABI header changed from selected control; only backend and runtime render consumers replaced'),indent=2))
(O/'delivery.json').write_text(json.dumps(dict(task='T3620',base='integration/me1@c5b73d3c / T3613 CONTROL / T3602',source_commit=source_commit,objects=rows,replace_archive_member='backend.cpp.o only in T3602 archive; retain Blackbox and other members',replace_runtime=['lift_videoout.o','lift_videocore_bridge.o','lift_render_job.o'],add_one='lift_async_present_on.o for experiment OR lift_async_present_off.o default',preserved='strong real presentation provider, PublishOutcome control accounting, Snapshots 0x480, mutex Result/abort, F4 drain/GPU fences, unique guest completion',risks='Guest indirects/ASC/descriptors/resources/imported bytes remain mutable/unretained; no graphics/performance PASS',tests=['contracts result.json','ASan/UBSan and QEMU CPU tests','roots/bank.json','ownership/worker-bank.json','asc/worker-bank.json'],e2='verify.py out/t3620 FINAL_ELF plus link map selected hashes and relocated ISA',status='PASS_CHANGED_OBJECTS_AND_DIRECTED_CONTRACTS_ONLY'),indent=2))
print('PASS six coherent objects, real provider, 0x480 ABI, unchanged consumers and input ISA')
