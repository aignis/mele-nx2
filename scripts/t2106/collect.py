"""Publish concise, reproducible T2106 evidence from the preserved local outputs."""
import hashlib,json,pathlib,re
R=pathlib.Path('/mnt/v/masseffect/me1-sw2');O=R/'out/t2106-linux';M=R/'out/wt-e2-fixed/metadata/t2106';M.mkdir(parents=True,exist_ok=True)
d=json.loads((O/'result.json').read_text());mapping=(O/'mapping-run.log').read_text(errors='replace');reserved=(O/'session-reserved.log').read_text();unreserved=(O/'session-unreserved.log').read_text();symbols=(O/'session-symbols.log').read_text();mp=(O/'mapping.map').read_text(errors='replace')
assert d['status']=='BLOCKED_VULKAN_PRESENT' and d['mapping_rc']!=0
assert 'T171_GPU_TIMING' in mapping and 'Presentation not supported on this platform' in mapping
assert 'T2106_BACKEND_READY_BEFORE_MAPPING' not in mapping
assert 'PASS_RESERVED_SESSION_PROFILER_OFF_NO_TASKS_NO_WRITES' in reserved
assert 'PASS_UNRESERVED_SESSION_PATH_ROUTES_TRUNCATION_ERRORS' in unreserved
for name in ['pf_switch_stop','lift_session_end','lift_session_reserve']:assert re.search(r' T '+name+r'$',symbols,re.M)
for name in ['lift_vc_init','Core::MemoryManager::MapMemory']:assert name in mp
sha=lambda p:hashlib.sha256(pathlib.Path(p).read_bytes()).hexdigest()
result=dict(task='T2106',source_commit=d['source_commit'],status='NEXT_BLOCKER_EXACT',contracts=dict(session_reserved='PASS',session_unreserved='PASS',profiler_off='PASS: PF_BUILD_ENABLE=0; zero task-create/open/write wrapper calls',memory_mapping='NOT_REACHED: lift_vc_init is correctly before first MapMemory, but backend initialization aborts while creating its Vulkan presentation surface'),link=dict(mapping_map=str(O/'mapping.map'),mapping_map_sha256=sha(O/'mapping.map'),mapping_symbols=['lift_vc_init','Core::MemoryManager::MapMemory'],session_symbols=['pf_switch_stop','lift_session_end','lift_session_reserve'],session_map=str(O/'session.map'),session_map_sha256=sha(O/'session.map')),blocker=dict(operation='lift_vc_init -> Vulkan::Swapchain -> CreateSurface',exact='Presentation not supported on this platform',environment='SDL offscreen creates the llvmpipe Vulkan device; X11 driver unavailable',replay=dict(submit='NOT_RUN',present='NOT_RUN',readback='NOT_RUN',drain='NOT_RUN')),artifacts=dict(result=str(O/'result.json'),mapping_log=str(O/'mapping-run.log'),session_reserved_log=str(O/'session-reserved.log'),session_unreserved_log=str(O/'session-unreserved.log')),production_modified=False,network=False,installations=False,thor=False,nro=False)
(M/'result.json').write_text(json.dumps(result,indent=2)+'\n');print(result['status'])
