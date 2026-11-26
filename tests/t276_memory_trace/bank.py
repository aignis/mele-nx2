from pathlib import Path
import subprocess,json,hashlib
R=Path(__file__).resolve().parents[2];T=Path(__file__).parent;O=R/'out/t276';E=T/'evidence'
# Run serially so the cost comparisons do not share their filesystem/CPU load.
for name in ['test_writer','calls','test_platform_writer','retry_reasons','cpu_cost','cost']:
 p=subprocess.run(['python3',str(T/(name+'.py'))],capture_output=True,text=True);(E/(name+'-suite.log')).write_text(p.stdout+p.stderr);assert p.returncode==0,(name,p.stderr[-2000:]);print('PASS',name,flush=True)
paths=['runtime/switch/Makefile.runtime-lift','runtime/switch/source/lift_session.c','runtime/switch/source/lift_memory_trace.h','runtime/switch/source/lift_memory_alloc.c','runtime/switch/source/lift_memory_file.c','runtime/switch/source/lift_guest_arena.c','runtime/switch/source/lift_heap_core.c','runtime/switch/source/lift_hle_oodle.c','scripts/t276_patch_shims.py','renderer/switch_videocore/diagnostics/t196_buffer_diag.cpp','renderer/switch_videocore/diagnostics/t272_stage_impl.h','renderer/switch_videocore/diagnostics/t249_oom_retry.h','renderer/switch_videocore/diagnostics/m2_buffer_allocation.h','renderer/switch_videocore/diagnostics/t276_vma_trace.cpp','renderer/switch_videocore/diagnostics/t276_memory_scope.h','renderer/switch_videocore/diagnostics/t276_vk_dispatch.h']
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
(E/'bank.json').write_text(json.dumps(dict(status='PASS',inputs={p:sha(R/p) for p in paths},scope='native CPU and Vulkan lavapipe, injected allocation/driver aborts; mock FS backend; representative serial CPU and GPU costs. No Horizon claim.'),indent=2))
