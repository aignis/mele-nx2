#!/usr/bin/env python3
# Small read-only audit of the supplied physical runs; no FTP or added runtime traces.
from pathlib import Path
import hashlib,json,re,sys
root=Path(sys.argv[1]) if len(sys.argv)>1 else Path('/home/icasula/e4-ftp-20261128/nro63-build-8e8261b5f69e3a9d9fb57601b6831463')
report=[]
for d in sorted(root.iterdir()):
 if not d.is_dir():continue
 manifest=json.loads((d/'manifest.sha256.json').read_text())
 for entry in manifest['files']:
  f=d/Path(entry['local']).name
  assert f.stat().st_size==entry['bytes'] and hashlib.sha256(f.read_bytes()).hexdigest()==entry['sha256'],f
 rows=[]
 for line in (d/'t8-telemetry.log').read_text().splitlines():
  if ' T63 ' not in line:continue
  prefix,gate=line.split(' T63 ',1)
  row={k:int(v) for k,v in (word.split('=',1) for word in gate.split())}
  row['sample_tick_ms']=int(re.search(r' tick=([0-9]+)',prefix)[1])
  rows.append(row)
 assert rows
 assert all(r['eligible']==r['wait']==r['attempts']==0 for r in rows)
 assert rows[-1]['open']==rows[-1]['close']==2
 close_index=next(i for i,r in enumerate(rows) if r['close']==2)
 first=rows[close_index];previous=rows[close_index-1] if close_index else None
 fatal=next(l for l in (d/'t8-fatal.log').read_text().splitlines() if l.startswith('T33_FATAL '))
 fatal_count=int(re.search(r'submit_total=([0-9]+)',fatal)[1])
 assert fatal_count>first['submit']
 toggles=[l for l in (d/'overlay.log').read_text().splitlines() if 'option=Avanzado_9' in l]
 if toggles:
  assert len(toggles)==3 and 'new=Espera .bik On activo=0 efectivo=0' in toggles[-1]
  assert all(r['req']==1 for r in rows if r['transitions']==3)
 item=dict(run=d.name,manifest_files_verified=len(manifest['files']),
           last_sample=rows[-1],second_close_window_ms=[previous['sample_tick_ms'] if previous else None,first['sample_tick_ms']],
           first_sample_after_second_close=first,fatal_submit=fatal_count,
           submits_after_second_close_lower_bound=fatal_count-first['submit']-1,overlay_toggles=toggles,
           conclusion='No successful submit sampled a live BIK-read handle, independent of On/Off. Fatal follows second tracked handle close.',
           gaps=['open/close count tracks first positive BIK read/handle close, not movie identities or playback endpoints',
                 'No per-handle read/close timestamp, size, offset or decode/presentation lifetime in these logs',
                 '5s sampler bounds handle transitions only; sticky fatal BIK name is last read, not active playback',
                 'QueueSubmit device loss detection is later than or equal to the underlying GPU fault; exact fault time unknown',
                 'Read-close-before-submit bank demonstrates sufficient mechanism; full real read sequence not recorded'])
 report.append(item)
 print(d.name,'verified',len(manifest['files']),'files; second-close window ms',item['second_close_window_ms'],
       'fatal follows by >=',item['submits_after_second_close_lower_bound'],'successful submits; On=',bool(toggles))
out=Path(__file__).resolve().parents[2]/'out/t63/lifetime'
out.mkdir(parents=True,exist_ok=True)
(out/'physical.json').write_text(json.dumps(report,indent=2)+chr(10))
