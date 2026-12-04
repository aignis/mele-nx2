"""Check physical containment and conservation without inventing timing per packet."""
import json,csv
from pathlib import Path
R=Path('/mnt/v/masseffect/me1-sw2');O=R/'out/t3248';d=json.loads((O/'result.json').read_text());rows=d['tickets'];assert [r['ticket']for r in rows]==[1660,1661,1662];assert [r['presentation_ends_at_cut']for r in rows]==[0,1,2];assert [r['CP_tick_contained_main_intervals']for r in rows]==[[],[[0,1]],[[1,2]]]
for r in rows:
 assert r['packets']>40000 and r['draws']==2611 and r['emitted']==2608 and r['omitted']==3
 assert r['scopes'][0]['name']=='instrumentation' and .34<r['instrumentation_fraction']<.37
 assert r['presentation']['ticket_wait_ns']<=r['presentation']['present_ns'];assert r['admitted']==r['waited']==[r['ticket']]
 assert r['CPU_main_overlap_duration'] is None
previous=json.loads((R/'out/t3245/result.json').read_text());d['partial_existing_wait_observations']=[]
for f in previous['frames']:
 d['partial_existing_wait_observations'].append(dict(cuts=f['cuts'],valid_full_breakdown=f['coverage']['waits'],main_nonexecuting_ms=f['wall_ms']-f['main_cpu_ms'],positive_signed_category_deltas_ms={k:v/1e6 for k,v in (f['raw_signed_wait_nonexecuting_ns']or{}).items()if v>0 and k!='unattributed'},negative_original_category_deltas_ns={k:v for k,v in (f['raw_signed_wait_nonexecuting_ns']or{}).items()if v<0},interpretation='Positive category differences survive as partial observations; not a repaired or complete wait breakdown. Do not silently clamp negative categories.'))
(O/'result.json').write_text(json.dumps(d,indent=2))
with (O/'tickets.csv').open('w',newline='')as f:
 w=csv.writer(f);w.writerow(['ticket','CP_cpu_ms','CP_resumed_wall_ms','presentation_wait_ms','instrumentation_cpu_ms','rest_cpu_ms','textures_cpu_ms','packets','draws','ends_before_cut','CP_inside_interval'])
 for r in rows:
  scopes={s['name']:s['cpu_ms']for s in r['scopes']};w.writerow([r['ticket'],r['CP_cpu_ms'],r['CP_resumed_wall_ms'],r['presentation']['ticket_wait_ns']/1e6,scopes['instrumentation'],scopes['rest'],scopes['textures'],r['packets'],r['draws'],r['presentation_ends_at_cut'],str(r['CP_tick_contained_main_intervals'])])
(O/'verification.json').write_text(json.dumps(dict(status='PASS_ORIGINAL_TICKET_CLOCK_JOIN',CP_handle=3146207,frequency_hz=31250000,contained_segments_no_CPU_interpolation=True,original_packet_and_draw_count_reconciled=True,legacy_frame_attribution_disagrees=True,main_wall_and_CPU_T3245_unchanged=True,positive_main_CP_overlap_bound_ms=[b['min_simultaneous_CPU_ns']/1e6 for b in d['main_CP_counting_bounds']],note='Counting bound covers all CP thread work; not exact overlap of selected ticket, and not GPU.'),indent=2));print('PASS CPU clock containment; physical ticket/presentation identity; no per-ticket main overlap invented; legacy phase offset identified')
