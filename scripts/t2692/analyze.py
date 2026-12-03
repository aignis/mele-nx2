"""Read-only R3 counter/source analysis; no implementation or candidate generation."""
import hashlib,json,sys
from pathlib import Path
root=Path(sys.argv[1]);out=root/'out/t2692';out.mkdir(exist_ok=True)
input_path=root/'out/t2691/comparison.json';r=json.loads(input_path.read_text())
records=r['evidence']['r3']['counter_records'];source=root/'out/t2632/work/source'
identity=json.loads((root/'out/t2632/source-identity.json').read_text());known={f['path']:f for f in identity['files']}
paths=['renderer/base133/layers/01/vk_rasterizer.cpp','renderer/base133/layers/01/backend.cpp','renderer/base133/base/video_core/renderer_vulkan/r3_metrics.h','renderer/base133/base/video_core/renderer_vulkan/resource_binding_plan.h','renderer/base133/base/video_core/renderer_vulkan/vk_pipeline_common.h']
sources=[]
for path in paths:
 data=(source/path).read_bytes();sha=hashlib.sha256(data).hexdigest();assert sha==known[path]['sha256']==known[path]['blob_sha256']
 sources.append(dict(path=path,sha256=sha,commit=identity['commit']))
classes=[]
for k,name in enumerate(['Draw (indexed included)','DrawIndirect invocation, not subdraw','DispatchDirect','DispatchIndirect']):
 samples=[x['fields'] for x in records if x['type']=='R3_OBJECT' and int(x['fields']['class'])==k];first,last=samples[0],samples[-1]
 numeric=['calls','emitted','wall_ns','bind_calls','bind_ns','object_ns'];v={key:int(last[key]) for key in numeric}
 classes.append(dict(class_id=k,route=name,last=v,not_emitted=v['calls']-v['emitted'],emission_fraction=v['emitted']/v['calls'] if v['calls'] else None,bind_fraction_of_wall=v['bind_ns']/v['wall_ns'] if v['wall_ns'] else None,first_to_last_unanchored_delta={key:int(last[key])-int(first[key]) for key in numeric}))
result=dict(task='T2692',input_sha256=hashlib.sha256(input_path.read_bytes()).hexdigest(),sources=sources,classes=classes,snapshots=[x['fields'] for x in records if x['type']=='R3_COUNTERS'],
semantics=[
'calls counts ObjectScope exits including early returns; emitted counts calls reaching Emitted after Vulkan draw/dispatch. Their ratio is NOT cache hit rate.',
'wall_ns includes all attempts and waits; object_ns is the subset of complete scope durations whose emitted flag is true, not time at the command instruction.',
'BindScope measures Rasterizer::BindResources only: includes resource lookup/preparation and compute clear/copy interception. Pipeline::BindResources later in Draw/Dispatch is outside BindScope, inside ObjectScope.',
'bind_ns overlaps wall_ns; emitted bind scopes overlap object_ns, rejected bind scopes need not. Never sum them or subtract all bind_ns from object_ns.',
'Snapshots are cumulative since process start, first snapshot frame1280; last frame2816. No tick/seq mapping: first-to-last deltas also do not correspond to #834 windows.',
'cp_cpu_ns uses CPU ticks while object timers use elapsed time including waits; denominators and scopes differ. Do not equate, subtract or attribute total CP to these counters.',
'plans/bytes are live gauges, not hits or compilations. No per-resource cardinality, hot-operation breakdown, dirty-state frequency, descriptor identity reuse or measured cache-hit rate.'],
code_routes=[
 dict(path=paths[0],line=227,detail='Draw: FlushPeriodically, pending operations, filtering, pipeline lookup, render preparation, Rasterizer::BindResources, vertex/index binding, Pipeline::BindResources, dynamic state, rendering and command emission still run.'),
 dict(path=paths[0],line=395,detail='DispatchDirect: pipeline lookup and HLE precede BindResources; successful path also applies pipeline resources and dispatch. Early returns cannot be classified more precisely by calls/emitted.'),
 dict(path=paths[0],line=540,detail='BindResources clears invocation arrays, creates push data, pushes UD, binds textures and buffers, performs DMA synchronization when required. Plan caches only stage list, buffer counts, total descriptor writes and uses_dma.'),
 dict(path=paths[0],line=766,detail='BindBuffers still reads fresh sharps, clamps ranges, finds and obtains buffers in two passes, handles special types, copies utility data as required, handles barriers/invalidation, and builds descriptor writes.'),
 dict(path=paths[0],line=866,detail='BindTextures still reads and validates fresh sharps, resolves mappings, mip fallback cardinalities and image/cache state. Dynamic indices must remain invocation-owned.')],
proposal=dict(change='Extend the pipeline-owned binding plan into a predecoded buffer-binding operation plan.',
 rationale='Class0 dominates cumulative sampled object wall time and executes BindResources almost once per emitted draw. Existing plan leaves buffer-type classification and invariant descriptor construction in each invocation. Counter evidence localizes the broad path, not the fraction this change can save.',
 scope='Precompute immutable buffer operation kind (ordinary/GDS/flat/clip/BDA/fault/shared), descriptor flags and constant descriptor-write fields per shader resource; execute that plan in the existing two-pass buffer resolver for graphics and compute. Exactly one general change; no draw elimination or persistent dynamic-resource cache.',
 invariants='Fresh sharps/user data, ranges, buffer IDs/handles, offsets, generations, resource synchronization, barriers, GPU invalidations, special copies and lifetime tracking remain dynamic. Keep two-pass buffer rebinding. Unified binding indices remain invocation-dependent because preceding images can consume variable fallback slots. Clip enable and shared size remain dynamic. No retained pointers into invocation vectors.',
 uncertainty='No physical evidence yet that invariant classification dominates binding cost; no performance estimate or promised win. Calls/emitted demonstrates emitted work, not cache misses. R1 is not involved.',
 measure='Compare proposed candidate directly against V1 in one session, same save from initial menu, no camera motion, Original and998/1007/3200. Use unchanged #834 extractor at35-55/55-75/75-95s: full intervals, both boundaries continuous, cadence<=7s, coverage>=6s and existing gates. Accept CP reduction only above max internal range with positive reduction omitting any one window; report main/wall/GPU too. T2691 R3 is diagnostic context, not replacement control.',
 attribution='For a future authorized candidate, record counter tick/seq and snapshot deltas around the fixed windows, identical instrumentation in V1/control; separate buffer-plan execution from texture and dynamic-resource resolution to test this hypothesis. Do not change window selection or infer gain from cumulative totals.',
 correctness='Differential descriptor-write/draw/dispatch output against V1 for normal/special buffers, null/invalid sharps, alternating pipelines, memory changes, barriers, fallback images and command-buffer lifetime; preserve physical view correctness. Indirect-draw coverage absent here must be exercised separately before general acceptance.'))
text=json.dumps(result,indent=2)+'\n';(out/'analysis.json').write_text(text);dest=Path(__file__).resolve().parents[2]/'metadata/tasks/T2692';dest.mkdir(parents=True,exist_ok=True);(dest/'analysis.json').write_text(text)
for c in classes:print(c['class_id'],c['route'],c['last'],'emission_fraction',c['emission_fraction'],'bind/wall',c['bind_fraction_of_wall'])
print('source verification PASS; proposal only; wrote',out/'analysis.json')
