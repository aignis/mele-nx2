"""Summarize stable clock strata; never invent cross-run camera alignment."""
from pathlib import Path
import json
R=Path('V:/masseffect/me1-sw2');O=R/'out/t2634';records={}
for label in ['f4','v1','r1']:
 result=json.loads((O/(label+'-analysis.json')).read_text());sessions=[]
 for s in result['sessions']:
  v=s['views'][0];groups={}
  for w in v['comparable_sample_windows']:
   clock='/'.join(str(w['clocks'][k][0]) for k in ['clk_cpu_mhz','clk_gpu_mhz','clk_emc_mhz'])
   g=groups.setdefault(clock,dict(windows=0,frames=0,seconds=0,profile_frame_ms_sum=0))
   g['windows']+=1;g['frames']+=w['frames'];g['seconds']+=w['seconds'];g['profile_frame_ms_sum']+=w['frames']*w['mean_frame_ms']
  for g in groups.values():g['sampled_wall_fps']=g['frames']/g['seconds'];g['weighted_profile_frame_ms']=g.pop('profile_frame_ms_sum')/g['frames']
  sessions.append(dict(build=s['build'],run=s['run'],path=str(O/'collection'/label/s['build']/s['run']),latest_header_tick=max((w['end_tick'] for w in v['sample_windows']),default=None),stable_clock_strata=groups,excluded_clock_transition_windows=v['excluded_comparison_windows'],settings=s['settings'],pm4_logged_error_matches=s['pm4_error_match_count'],scope='Clock matched descriptive data; view equivalence not accredited'))
 records[label]=sessions
common=sorted(set(k for s in records['f4'] for k in s['stable_clock_strata']) & set(k for s in records['v1'] for k in s['stable_clock_strata']))
summary=dict(task='T2634',sessions=records,common_clock_strata=common,equivalent_view_windows=[],comparison_status='CLOCK_STRATA_AVAILABLE_VIEW_ALIGNMENT_UNPROVEN',limits=['Do not compare aggregates as an accepted optimization: matching clocks alone does not establish matching camera, workload, or game phase.','SAMPLER header ticks measure interval wall duration; cumulative PROFILE deltas give interval means, not individual frame timings.','Intervals crossing clock transitions are excluded from stable strata; unseen changes within sample windows cannot be excluded.','Zero textual PM4 error matches is not proof of no rendering fault. Preserve partial/empty logs from failed R1.'])
(O/'comparison.json').write_text(json.dumps(summary,indent=2)+'\n');print(json.dumps(dict(common_clocks=common,runs={k:[s['run'] for s in v] for k,v in records.items()}),indent=2))
