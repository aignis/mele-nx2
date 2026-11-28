"""Record the single T850 trial and frozen capture/reference identities."""
import hashlib,json,re,sys
from pathlib import Path
root=Path(__file__).resolve().parents[2]
run=Path(sys.argv[1]); control=Path(sys.argv[2]); sha=lambda p:hashlib.file_digest(p.open('rb'),'sha256').hexdigest()
m=json.loads((root/'out/t772/capture/manifest.json').read_text()); cap=root/'out/t772/capture'/Path(m['capture']).name
assert sha(cap)==m['sha256'],'capture identity changed'
a=json.loads((run/'audit.json').read_text()); text=(run/'stderr.log').read_text(errors='replace')
refs=[{'file':p.name,'sha256':sha(p),'bytes':p.stat().st_size} for p in sorted(control.glob('*.rgba'))]
assert len(refs)==3,'missing lavapipe references'
result={'capture_sha256':m['sha256'],'submits':m['submits'],'lavapipe_rgba':refs,
 'mapping_log':[s for s in text.splitlines() if s.startswith('T850_')],
 'nvidia':a['nvidia_2080ti_logged'],'validation':a['validation_layer_logged'], 'exit':a['receipt']['exit'],
 'submit_gfx_return_logged':'T8B_ABI submit_gfx' in text,'images':a['images'],'device_lost_observed':a['device_lost_logged'],
 'blocker':'register_buffers=0; access violation before submit_gfx return; exact faulting instruction/address not captured',
 'command':f"submit_gfx DCB=0x{m['submits'][0]['dcb']:x} bytes=0x{m['submits'][0]['dcb_bytes']:x}",
 'limits':['No first draw or RGBA acceptance established.','No reference equivalence established.','Exactly one T850 renderer trial; no retry after new blocker.']}
(run/'t850-result.json').write_text(json.dumps(result,indent=2)+'\n');print(json.dumps({k:v for k,v in result.items() if k not in ('mapping_log','lavapipe_rgba')},indent=2))
