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
backend=(O/'backend.cpp.o.receipt.json');x=json.loads(backend.read_text());source=subprocess.check_output(['git','-C',str(O.parent.parent),'show',x['sources'][0]['commit']+':'+x['sources'][0]['git_path']],text=True)
source=source.removeprefix('extern "C" void lift_async_present_handoff(void);\n').replace('lift_async_present_handoff();','').removesuffix('\nextern "C" int lift_vc_is_cp_thread(void){return context && context->gpu && context->gpu->IsCpThread();}\n')
assert hashlib.sha256(source.encode()).hexdigest()=='7500aeb52671bed8c6a51da205860d0ed4ceb238dbeafd6dd7bcd48e1c024bf1','Reference drain/fence path differs beyond hooks'
(O/'delivery.json').write_text(json.dumps(dict(task='T3609',objects=rows,replace_archive_member='backend.cpp.o in the selected F4+Blackbox library; keep all other members including T3606 untouched',replace_runtime=['lift_videoout.o','lift_videocore_bridge.o'],add_exactly_one=['lift_async_present_on.o for the experiment OR lift_async_present_off.o for default'],link_check='python3 scripts/t3609/verify.py out/t3609 PATH_TO_FINAL_ELF; additionally verify selected object hashes/map and relocated ISA',handoff='bridge and API mutexes held before acknowledgement; drain and GPU fences byte-identical after removing two hooks',tests=['ASan/UBSan production coordinator + actual guest completion helper','AArch64 QEMU CPU fixture','T2004 actual bridge/backend root overwrite/ownership/DeviceLost','T2004 production worker ownership and cancellation','T3522 suspended ASC detector and reference drain'],risks=['Indirect streams, ASC rings, descriptors, resource contents, aliases and imported guest buffers remain mutable/unretained','Source locks do not intercept raw CPU stores/free/reuse','Same baseline locks can retain baseline ASC producer cycles; no general progress guarantee','CP-origin mutating VO requests rejected before publication; read-only queries remain available','No Switch graphics or net performance evidence; waiting may move to next submit'],ticket_envelope_ms_per_presentation=61.3722304,credited_global_gain=None,status='DIRECTED_CPU_AND_SWITCH_OBJECTS_ONLY'),indent=2))
print('PASS input ISA; reference present drain/fences unchanged; delivery.json ready')
