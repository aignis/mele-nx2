"""Select receipt-verified T3192 runtime inputs; defer shared source reconciliation."""
import json,hashlib
from pathlib import Path
R=Path('/mnt/v/masseffect/me1-sw2');O=R/'out/t3207';d=json.loads((R/'out/t3192-build/objects.json').read_text());sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest();rows=[]
for row in d['objects']:
 assert sha(row['path'])==row['sha256'] and sha(row['receipt'])==row['receipt_sha256']
 rec=json.loads(Path(row['receipt']).read_text());assert all(r['sha256_before']==r['sha256_after']==r['git_blob_sha256'] for r in rec['sources']+rec['headers'])
 rows.append(dict(row,selection='DEFER_COMBINE_E4_AND_FINAL_E3' if row['member'] in ('lift_nro_io.o','lift_overlay.o') else 'RECEIPT_VERIFIED_T3192_INPUT'))
combined=R/'out/t3208/handoff.json'
if combined.exists():
 ready=json.loads(combined.read_text())
 for obj in ready['objects']:
  assert sha(obj['path'])==obj['sha256'] and sha(obj['receipt'])==obj['receipt_sha256'];rows=[r for r in rows if r['member']!=obj['member']];rows.append(dict(obj,selection='COMBINED_T3208_READY'))
result=dict(task='T3207',T3192_commit=d['source_commit'],objects=rows,required_link_flag='-Wl,--wrap=threadWaitForExit',pending=['Preserve E4 ring/overlay epilogue closure while merging T3192 and final E3 HUD; recompile shared objects','Revalidate writer dependency lift_frame_accounting.h (T3192 adds diagnostic field and auxiliary APIs)','Select final HUD/runtime objects then run-link/check_nro; no link claimed'],archive_status='PASS_REAL_TEN_MEMBERS_UNIQUE')
(O/'runtime-selection.json').write_text(json.dumps(result,indent=2)+'\n');print('Verified T3192 inputs:',len(rows),'shared IO/overlay deferred')

