"""Compare completed STOR+SIZE samples only; no active receipt reads or FTP."""
import json,datetime
from pathlib import Path
def rows(path):
 if not Path(path).exists():return []
 result=[]
 for l in Path(path).read_text().splitlines():
  try:result.append(json.loads(l))
  except ValueError:pass # ongoing final append is not a verified sample
 return result
def stats(data):
 usable=[r for r in data if r.get('action')=='uploaded_SIZE' and r.get('status')=='size_verified' and r.get('transfer_seconds') and r['remote_size']==r['bytes']]
 large=[r for r in usable if r['bytes']>=1048576 and r['path'].endswith('.xxx')]
 def group(rs):
  b=sum(x['bytes'] for x in rs);seconds=sum(x['transfer_seconds'] for x in rs)
  return dict(files=len(rs),bytes=b,STOR_seconds=seconds,MB_per_s=b/seconds/1e6 if seconds else None)
 return dict(all_uploaded=group(usable),xxx_at_least_1MiB=group(large))
previous=stats(rows('out/t3151/xbox-resume/progress.jsonl'));current_rows=rows('out/t3017/wifi-resume-20261204/progress.jsonl');current=stats(current_rows)
a=previous['xxx_at_least_1MiB']['MB_per_s'];b=current['xxx_at_least_1MiB']['MB_per_s']
r=dict(task='T3017',utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),previous=previous,current=current,new_wifi_verified_routes=len(current_rows),new_wifi_verified_bytes=sum(x['bytes'] for x in current_rows),large_xxx_rate_ratio=b/a if a and b else None,limits='Completed uploads only; excludes reconciled SIZE routes. STOR timer includes FTP command pacing and data stream, excludes other commands and hashing. Same extension/size stratum, different files; not a controlled wifi-only causal comparison. No rate claim before fresh uploads.')
Path('out/t3017/wifi-metrics.json').write_text(json.dumps(r,indent=2));print(json.dumps(r,indent=2))
