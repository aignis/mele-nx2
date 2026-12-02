"""Publish the concrete Linux portability/harness impediment, without a runtime PASS."""
import pathlib,json,subprocess,hashlib,shutil
R=pathlib.Path('/mnt/v/masseffect/me1-sw2');W=R/'out/wt-e2-fixed';O=R/'out/t2099-linux-f2';S=pathlib.Path('/tmp/me1-build/t2099/source');D=W/'metadata/t2099';D.mkdir(exist_ok=True)
sha=lambda p:hashlib.sha256(pathlib.Path(p).read_bytes()).hexdigest()
p=json.loads((O/'probe.json').read_text());deps=[]
for d in O.glob('*.d'):
 paths=d.read_text().replace('\\\n',' ').split(':',1)[1].split();selected=[]
 for x in paths:
  path=pathlib.Path(x)
  if any(k in x for k in ['t8_dirty_scanner.h','amdgpu/liverpool.h','texture_cache/texture_cache.h','vk_rasterizer.h','core/memory.h','commands116.h']):
   row=dict(path=x,sha256=sha(path))
   if path.is_relative_to(S):gp=path.relative_to(S).as_posix()
   elif x.startswith('/tmp/me1-build/t2099/include/'):gp='renderer/base133/base/'+x.split('/include/',1)[1]
   else:gp=None
   if gp:
    blob=subprocess.check_output(['git','--git-dir='+str(R/'.git'),'show',p['source_commit']+':'+gp]);row.update(git_path=gp,git_blob_sha256=hashlib.sha256(blob).hexdigest());assert row['sha256']==row['git_blob_sha256']
   selected.append(row)
 deps.append(dict(depfile=str(d),sha256=sha(d),selected_headers=selected));shutil.copy2(d,D/d.name)
for n in ['probe.json','t27-probe.json','buffer-corrected.json']:shutil.copy2(O/n,D/n)
bank=W/'metadata/t2098/reused-t2093-bank.json'
result=dict(task='T2099',status='IMPEDIMENT_LINUX_PORTABILITY_AND_T27_CONTRACT',source_commit=p['source_commit'],dependencies=deps,bank_2_4=dict(path='metadata/t2098/reused-t2093-bank.json',sha256=sha(bank),repeated=False),
 blockers=[
 dict(path='renderer/base133/layers/09/liverpool.cpp',line=1465,reason='Unconditional Candidate115::CheckDestination requires Core::Memory::ManagedMinimum and T8::guest_size/mapped, absent from the existing Linux MemoryManager and guest-memory header. Replacing with the Switch memory shim would violate the requested Linux MemoryManager contract.'),
 dict(path='tests/t27_submit/backend_probe.inc',line=21,reason='Old T27 probe expects T8::AsyncSubmitEnabled and Context::in_flight (capacity 2); effective F2 backend has pending T2004::Queue with CP tickets and MaxBatches=4. Direct reuse cannot establish 2.2 ordering/drain; probe contract needs adaptation.'),
 dict(path='renderer/base133/layers/01/backend.cpp',line=477,reason='Linux compilation needs lift_session_path declaration and implementation. Existing runtime header fixes declaration in test probe; no Linux implementation was linked.'),
 dict(path='renderer/base133/layers/01/buffer_cache.cpp',line=1211,reason='Historical flags miss existing diagnostics include. Adding it resolves t32_pc_bank.inc lookup; remaining Blackbox116::Command uses require the existing commands116.h wrapper to be explicitly included in Linux TUs (currently include guarded by __SWITCH__).')],
 historical_inputs_missing=p['missing_historical_link_inputs'],submit='NOT_RUN',present='NOT_RUN',readback='NOT_RUN',immutable_capture='NOT_RUN',order_and_drain='NOT_RUN',link_map=None,executed_f2_routes=[],scope='Syntax/dependency evidence only. No replay execution, Normandy, THOR-2 or GPU equivalence claim.',thor_occupied=False,dependencies_installed=False,nro=False,ftp=False,production_modified=False)
(D/'result.json').write_text(json.dumps(result,indent=2)+'\n');print(result['status'],len(deps),'depfiles; no execution/map')
