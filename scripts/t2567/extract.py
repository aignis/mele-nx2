"""Reduce cumulative T2567 telemetry into shared submit/flip comparison windows."""
from pathlib import Path
import argparse,json,re,gzip
p=argparse.ArgumentParser();p.add_argument('input',type=Path);p.add_argument('output',type=Path);p.add_argument('--seconds',type=float,default=60);a=p.parse_args()
text=gzip.open(a.input,'rt',errors='replace').read()if a.input.suffix=='.gz'else a.input.read_text(errors='replace')
rows=[]
for line in text.splitlines():
 if 'T2567 submit_window 'not in line:continue
 row={k:int(v)if v.isdigit()else v for k,v in re.findall(r'(\w+)=(\S+)',line.split('T2567 submit_window ',1)[1])}
 if rows and row==rows[-1]:continue
 if rows:assert row['timestamp_ns']>rows[-1]['timestamp_ns'] and all(row[k]>=rows[-1][k]for k in ['cumulative_total','cumulative_live_wait','cumulative_flips']),'Mixed sessions/reset: select one run'
 rows.append(row)
assert len(rows)>=2,'Telemetry unavailable: comparison invalid'
windows=[];start=rows[0]
for end in rows[1:]:
 seconds=(end['timestamp_ns']-start['timestamp_ns'])/1e9
 if seconds<a.seconds:continue
 total=end['cumulative_total']-start['cumulative_total'];live=end['cumulative_live_wait']-start['cumulative_live_wait'];flips=end['cumulative_flips']-start['cumulative_flips'];assert 0<=live<=total
 windows.append(dict(start_ns=start['timestamp_ns'],end_ns=end['timestamp_ns'],seconds=seconds,submits=total,live_wait=live,live_percent=100*live/total if total else None,flips=flips,present_api_s=flips/seconds,enqueue_failures=end['enqueue_failures']-start['enqueue_failures'],next_step='copy live indirects preserving GPU coherence'if total and live/total>0.5 else None));start=end
assert windows,'No complete comparison window'
a.output.write_text(json.dumps(dict(task='T2567',windows=windows,limits=['Present API requests/s, not rendered FPS; compare F4 over matching physical conditions','Baseline excluded; cumulative deltas recover intermediate enqueue losses; missing end samples invalidate that window','Shared T633 queue budget 256 batches/8MiB per run; lost IO/batches must be checked in recorder as well']),indent=2)+'\n')
print('WINDOWS',len(windows),'LIVE_PERCENT',[round(w['live_percent'],3)if w['live_percent']is not None else None for w in windows])
