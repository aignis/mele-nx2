"""Read-only visual preflight; T3291 binding awaits E2 final artifact schema.
Never compiles, runs a bank, or promotes provisional artifacts to PASS.
"""
from pathlib import Path
import hashlib,json,datetime
R=Path('V:/masseffect/me1-sw2');O=R/'out/t3315';O.mkdir(exist_ok=True)
# Same byte hashing/path conversion as scripts/t3291/verify.py at a024c7b7.
def path(p):return Path(p.replace('/mnt/v/','V:/'))
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
files=[]
for name in ['preparation.json','joint-selection.json']:
 p=R/'out/t3308'/name
 if p.exists():
  data=json.loads(p.read_text());files.append(dict(path=str(p),sha256=sha(p),status=data.get('status'),source_commit=data.get('source_commit')))
r=dict(task='T3315',status='WAITING_FINAL_E2_ARTIFACTS',valid_delivery=False,utc=str(datetime.datetime.now(datetime.timezone.utc)),provisional_inputs=files,required_visual_states=['OFF','transition','joint','saved','failure'],required_gates=['E2 final bank and selection with exact source commit','final NRO path and SHA256 verified before and after read-only inspection','runtime settings provider present and effective/unknown flags reviewed','essential measurements complete; missing evidence prohibits acceptance','each final image hash and rasterizer sources bound to selected objects and build receipts','manual final-image legibility and closed-menu inspection','closure/dwell evidence labelled synthetic or real without conflation'],reuse='T3291 a024c7b7 verifier: NRO/selection/object/receipt/blob/image binding; E2 rasterized bank only, no duplicate execution',limits='No final candidate inspected, bound or accepted; provisional T3308 selection is not final.')
(O/'preparation.json').write_text(json.dumps(r,indent=2));print(r['status']);print([(f['path'],f['status']) for f in files])
