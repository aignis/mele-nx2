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
