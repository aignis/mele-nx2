import json,shutil
from pathlib import Path
import compare as m
O=m.R/'out/t3199';source=m.R/'out/t2643/switch.map'
r=m.compare(source);assert r['parsed_records']==32738 and not r['changed'] and not r['removed'] and not r['relocated_contributions']
(O/'census-self.json').write_text(json.dumps(r,indent=2)+'\n')
logical=str(m.R/'out/t2643/sw_libm_shims.o');staged=O/'test-changed-same-name.o';shutil.copy2(logical,staged)
with staged.open('ab') as f:f.write(b'T3199 content-delta test\n')
s=m.compare(source,{logical:str(staged)});assert len(s['changed'])==1 and s['changed'][0]['input']==logical and s['changed'][0]['reason']=='same path changed bytes';assert s['relocated_contributions'] and not s['removed']
(O/'same-name-changed.json').write_text(json.dumps(s,indent=2)+'\n');print('PASS frozen T2643 census/map:32738 records,zero changes; changed bytes under same name selected',len(s['relocated_contributions']),'relocated contributions')
