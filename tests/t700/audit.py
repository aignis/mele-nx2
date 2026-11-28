#!/usr/bin/env python3
# Read-only coverage audit of existing Bink signals.
from pathlib import Path
import collections,hashlib,json,re,subprocess,sys
root=Path(__file__).resolve().parents[2]
runs=Path(sys.argv[1]) if len(sys.argv)>1 else Path('/home/icasula/e4-ftp-20261128/nro63-build-8e8261b5f69e3a9d9fb57601b6831463')
out=root/'out/t700';out.mkdir(parents=True,exist_ok=True)
def location(path,anchor,limitation):
 text=(root/path).read_text();assert anchor in text,(path,anchor)
 return dict(path=path,line=text[:text.index(anchor)].count(chr(10))+1,
             anchor=anchor,sha256=hashlib.sha256(text.encode()).hexdigest(),limitation=limitation)
locations=[
 location('runtime/bare/libc_shims.c','if(t537_bink_handle && len>=4','Positive file read ends at FHClose, not decode/present lifetime'),
 location('renderer/switch_videocore/diagnostics/t8_oom_diag.cpp','void t33_bink_read','Sticky last-read name, no playback end'),
 location('tools/patch_hle_fn.py','Bink cooperative retry','Worker-not-started retry hook, no movie begin/end'),
 location('runtime/bare/bink_yield.S','me1_bink_not_started_yield:','Only cooperative yield, no movie instance/lifecycle'),
 location('runtime/switch/source/lift_render_job.c','RENDER_FLIP id=','Generic draw/dispatch counts, no movie identity/end'),
 location('runtime/switch/source/lift_render_job.c','static void jobdump_write','Host-only selected flip memory/PM4, no lifecycle event stream'),
 location('renderer/replay/me1_replay.cpp','const bool movie_job =','Legacy heuristic dispatches>0 and draws<=2, not a proven end predicate'),
 location('renderer/replay/me1_replay.cpp','lift_perf_movie_route(movie_flip, gpu_planes)','Legacy renderer route decision, not used by video_core'),
 location('runtime/switch/source/lift_videocore_bridge.c','int lift_vc_bridge_capture_submit','Actual video_core DCB/CCB snapshots, no movie ownership'),
 location('runtime/switch/source/lift_videocore_bridge.c','static void bridge_sink','Generic presentation, no movie ownership/end'),
 location('runtime/switch/Makefile.runtime-lift','GFX_O := lift_render_job.o lift_videocore_bridge.o','video_core list excludes legacy me1_replay movie routing')]
subprocess.run([sys.executable,str(root/'tests/t63/physical_lifetime.py'),str(runs)],check=True)
physical=json.loads((root/'out/t63/lifetime/physical.json').read_text())
coverage=[]
for entry in physical:
 d=runs/entry['run']
 rows=[dict(re.findall(r'([a-z0-9_]+)=([^ ]+)',line)) for line in (d/'t8-fatal.log').read_text().splitlines() if line.startswith('T33_SUBMIT ')]
 assert len(rows)==64
 counts=collections.Counter()
 for f in d.iterdir():
  if f.suffix in ['.log','.partial']:
   text=f.read_text(errors='replace')
   for marker in ['RENDER_FLIP','JOBDUMP','MOVIE_ROUTE','BinkOpen','BinkClose','BinkNextFrame']:
    counts[marker]+=text.count(marker)
 assert not any(counts.values()),counts
 coverage.append(dict(run=d.name,second_close_window_ms=entry['second_close_window_ms'],
   successful_submits_after_second_close_lower_bound=entry['submits_after_second_close_lower_bound'],
   fatal_tail_seq=[int(rows[-1]['seq']),int(rows[0]['seq'])],
   fatal_tail_ms=int(rows[0]['tick_ms'])-int(rows[-1]['tick_ms']),
   submits_with_dispatches=sum(int(r['dispatches'])>0 for r in rows),
   submits_with_draws=sum(int(r['draws'])>0 for r in rows),
   absent_markers=dict(counts),last_read_name=rows[0]['bink']))
result=dict(source_base='8d507c22',locations=locations,physical=coverage,
 conclusion='No complete playback-lifetime signal found in audited runtime/hooks/capturers. Runs cannot identify visual completion of loader two.',
 gaps=['Two tracked handle closes do not identify two distinct playback instances',
       'GPU fault onset can precede QueueSubmit detection',
       'Generic compute work or a compute-free submit is not a movie start/end predicate',
       'Selected frame captures validate individual pixels/shaders, not continuity through an uncaptured transition'],
 proposed_distinct_experiment=[
  'Separate explicit Global submit wait Off/On, default Off; no handle/time heuristic',
  'On: after every successful SubmitExecution wait submitted signal_value using existing WaitScope/Wait; no recursive Finish',
  'Enable before loader two; maintain across visual transition and ten-minute first scene; matched Off run with identical build/settings',
  'Reuse counters: waits/returned match On-window successful submits; verify tick coverage/errors and exact toggle boundaries',
  'Keep EOS, productive waits, memory and audio; compare DeviceLost/frame times. Success implicates global GPU-overlap sensitivity, not a Bink/EOS root cause'])
(out/'coverage.json').write_text(json.dumps(result,indent=2)+chr(10))
for r in coverage:print(r['run'],'tail_ms',r['fatal_tail_ms'],'post_close_submits>=',r['successful_submits_after_second_close_lower_bound'])
print('T700 PASS locations=',len(locations),'complete playback signal absent in audited sources; evidence',out/'coverage.json')
