"""Check real Switch objects and compile the optional diagnostic path separately."""
import pathlib, json, subprocess, hashlib, sys
O=pathlib.Path('/mnt/v/masseffect/me1-sw2/out/t2003-f2-diagnostics'); W=pathlib.Path('/tmp/me1-build/t2003')
recipe=json.loads((O/'recipe.json').read_text()); objects=json.loads((O/'objects.json').read_text())
sha=lambda p:hashlib.sha256(pathlib.Path(p).read_bytes()).hexdigest()
tools='/opt/devkitpro/devkitA64/bin/aarch64-none-elf-'
nm=lambda p:subprocess.check_output([tools+'nm','-C','-u',str(p)],text=True)
r=next(x for x in objects['objects'] if 'vk_rasterizer' in x['member']);off=nm(r['path'])
for name in ['T577Draw','T577Mark','t537_work']:assert name not in off,name
assert 'PopPendingOperationsCached' in off and 'Scheduler::PopPendingOperations()' not in off
unit=next(u for u in recipe['units'] if 'vk_rasterizer' in u['unit']);cmd=unit['command'].copy();cmd.insert(1,'-DME1_RENDERER_OBJECT_DIAGNOSTICS=1');cmd[cmd.index('-o')+1]=str(W/'diagnostics-on.o');cmd[cmd.index('-MF')+1]=str(W/'diagnostics-on.d')
result=subprocess.run(cmd,stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True);(O/'diagnostics-on.log').write_text(result.stdout+result.stderr);assert result.returncode==0,result.stderr[-2000:]
on=nm(W/'diagnostics-on.o')
for name in ['T577Draw','T577Mark','t537_work']:assert name in on,name
s=next(x for x in objects['objects'] if 'vk_scheduler' in x['member']);dis=subprocess.check_output([tools+'objdump','-drC',s['path']],text=True)
def section(name):
 start=dis.index('<Vulkan::Scheduler::'+name+'()>:');end=dis.find('\nDisassembly of section',start)
 return dis[start:end if end!=-1 else None]
cached=section('PopPendingOperationsCached');explicit=section('PopPendingOperations')
assert 'MasterSemaphore::Refresh()' not in cached
assert 'MasterSemaphore::Refresh()' in explicit
for name in ['T577Draw','T577Mark','t537_work']:assert name not in cached
p=next(x for x in objects['objects'] if 'vk_pipeline_cache' in x['member']);assert b'T235_SPECIALIZATION exact_hit source=memory_or_preload' not in pathlib.Path(p['path']).read_bytes()
pipeline_path='renderer/base133/base/video_core/renderer_vulkan/vk_pipeline_cache.cpp'
baseline=subprocess.check_output(['git','-C',recipe['source_repo'],'show',recipe['base_commit']+':'+pipeline_path]).decode()
expected='\n'.join(line for line in baseline.split('\n') if 'T235_SPECIALIZATION exact_hit source=memory_or_preload' not in line)
assert (O/'source'/pipeline_path).read_text()==expected,'Pipeline behavior changed beyond hit logging'
for x in objects['objects']:
 assert sha(x['path'])==x['sha256'] and sha(x['receipt'])==x['receipt_sha256']
 receipt=json.loads(pathlib.Path(x['receipt']).read_text())
 assert all(f['git_blob_sha256']==f['sha256_before']==f['sha256_after'] for f in receipt['sources']+receipt['headers'])
verification=dict(task='T2003',status='PASS_TARGETED_BANK_AND_SWITCH_OBJECTS',source_commit=recipe['source_commit'],base_commit=recipe['base_commit'],objects=objects['objects'],bank=json.loads((O/'bank/bank.json').read_text()),machine_code_checks=dict(diagnostics_OFF_has_no_per_object_hooks=True,diagnostics_ON_compiles_and_preserves_hooks=True,cached_drain_has_no_driver_refresh=True,explicit_drain_keeps_driver_refresh=True,pipeline_hit_log_absent=True,pipeline_bindings_module_index_hash_preserved=True),diagnostic_ON_object_sha256=sha(W/'diagnostics-on.o'),diagnostics='OFF by default; opt-in recompilation restores legacy per-object diagnostic events and their locking costs. Fatal/submission diagnostics retained.',integration='Delta only; E2 must integrate and compose F2 in phase order.',limits=recipe['limits']+['No global provenance PASS. Inherited objects not rebuilt or accredited.','Driver behavior simulated in bank; ON compilation is not Vulkan execution.'])
(O/'verification.json').write_text(json.dumps(verification,indent=2));print(json.dumps(verification['machine_code_checks']))
