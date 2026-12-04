"""Preserve seven complete pairs plus fresh pair8 and every no-sampler control."""
import json
from pathlib import Path
R=Path('V:/masseffect/me1-sw2/out/t3092');O=R/'combined';O.mkdir(exist_ok=True)
old=json.loads((R/'batch-v2/capture.json').read_text())['windows']
new=json.loads((R/'pair8/capture.json').read_text())['windows']
assert len(new)==4 and [(w['pair'],w['mode']) for w in new]==[(0,'none'),(8,'raw'),(8,'pc'),(9,'none')]
keep=[dict(w,run_dir=str(R/'batch-v2'),session='first') for w in old if w['pair']<=7]
assert len(keep)==15
keep.extend(dict(w,run_dir=str(R/'pair8'),session='second') for w in new)
(O/'capture.json').write_text(json.dumps(dict(windows=keep,limits=['Pair8 completed in a fresh session after interruption; all three no-sampler controls retained. Incomplete pair8 from first session excluded.']),indent=2)+'\n')
print('COMBINED',len(keep),'complete windows')
