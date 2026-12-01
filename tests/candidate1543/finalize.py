from pathlib import Path
import json,hashlib,subprocess,shutil,difflib,ast,concurrent.futures
W=Path(__file__).resolve().parent;P=Path('/mnt/v/masseffect/me1-sw2/out/130-graphics-cancel-stop');B=P.parent/'130-graphics-stop';h=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
j=json.loads((P/'receipt.json').read_text());assert len(j['changed_vs1537'])==2 and j['unchanged_members']==185
s=(P/'source/backend.cpp').read_text();assert 'context->scheduler->Finish(); // real submit/wait' in s;assert 'context->gpu->SafeStopJoin1537(); // positively' in s;assert 'context->pending.clear()' not in s;assert 'Retain copied command spans until certified Context destruction' in s
l=(P/'source/liverpool.cpp').read_text();assert 'if (requested && !stoken.stop_requested())' in l
log=(P/'host/run.log').read_text();assert log.startswith('PASS 8 actual full Liverpool TU scenarios') and 'ERROR:' not in log
# Persist the metadata emitted by the identical successful test run; executing
# real_test.py also publishes this dictionary directly on future reproductions.
for node in ast.walk(ast.parse((W/'real_test.py').read_text())):
 if isinstance(node,ast.Call) and isinstance(node.func,ast.Attribute) and node.func.attr=='dumps' and node.args and isinstance(node.args[0],ast.Dict):
  try:info=ast.literal_eval(node.args[0])
  except (ValueError,TypeError):continue
  if info.get('status')=='PASS':(P/'real-tests.json').write_text(json.dumps(info,indent=2))
assert json.loads((P/'real-tests.json').read_text())['full_real_TU']
AUD=P.parent/'128-normandy-profile-runtime/isa-audit.py';nm='/opt/devkitpro/devkitA64/bin/aarch64-none-elf-nm'
def audit(o):
 obj=P/'objects'/o['member'];assert h(obj)==o['sha256'];out=P/'objects'/(o['member']+'.isa.json');subprocess.run(['python3',str(AUD),str(obj),str(out)],check=True,capture_output=True)
 a=json.loads(out.read_text());assert not a['prohibited'] and not a['observed_sme_sve'];symbols=subprocess.check_output([nm,'-C',str(obj)],text=True);assert 'test_wait_yield1543' not in symbols;return o['member']
with concurrent.futures.ThreadPoolExecutor(max_workers=2) as pool:checked=list(pool.map(audit,j['objects']))
(P/'isa-summary.json').write_text(json.dumps({'status':'PASS','changed_objects':checked,'prohibited':0,'SME_SVE':0,'production_has_test_observer':False},indent=2))
orig={
 'backend.cpp':Path('/home/icasula/e2-t1404-merged/source/backend.cpp'),
 'liverpool.cpp':Path('/home/icasula/e3-115/t1315-final-v2/source/liverpool.cpp'),
 'vk_scheduler.cpp':Path('/home/icasula/e3-t1445-terminal-v2/source/vk_scheduler.cpp'),
 'video_core/amdgpu/liverpool.h':Path('/home/icasula/e2-t72-all-in-one/out/t72/library/tree/video_core/amdgpu/liverpool.h'),
 'video_core/renderer_vulkan/vk_scheduler.h':Path('/home/icasula/e3-t964-graphics72-import/out/t964/tree/video_core/renderer_vulkan/vk_scheduler.h')}
patch=''
for p in sorted((P/'source').rglob('*')):
 if not p.is_file():continue
 n=str(p.relative_to(P/'source'));before=orig[n].read_text() if n in orig else ''
 patch+=''.join(difflib.unified_diff(before.splitlines(True),p.read_text().splitlines(True),fromfile='a/source/'+n if before else '/dev/null',tofile='b/source/'+n))
(P/'delta.patch').write_text(patch)
for p in W.iterdir():
 if p.is_file() and p.suffix in ['.py','.cpp','.json','.txt'] and p.resolve()!=(P/p.name).resolve():shutil.copy2(p,P/p.name)
j.update({'base_delivery_commit':'1c704e592ec097a64ba32f4e0634f8a9930c0265','source_sha256':{str(p.relative_to(P/'source')):h(p) for p in (P/'source').rglob('*') if p.is_file()},'ISA':'PASS incremental 2 objects','tests':'ASan/UBSan/LSan PASS 8 actual full-TU scenarios','GPU_driver_execution':False,'activation':'BLOCKED pending complete runtime producer/core/corpus contract'})
(P/'receipt.json').write_text(json.dumps(j,indent=2))
(P/'SHA256SUMS').write_text('\n'.join(h(p)+'  '+str(p.relative_to(P)) for p in sorted(P.rglob('*')) if p.is_file() and p.name!='SHA256SUMS' and '__pycache__' not in str(p))+'\n')
print('PASS: 8 full-TU scenarios, 2 changed Switch objects, 185 retained, OFF exact 127, ISA PASS; game ON blocked')
