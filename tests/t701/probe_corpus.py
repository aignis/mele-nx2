"""Prepare an isolated lifted assembly corpus for fixed720 observation.
Never edits a shared corpus: input and output must differ. Link resulting objects
with lift_fixed720_probe.S and lift_session.c (or E2's compatible callback).
"""
from pathlib import Path
import sys,hashlib,json,re
src=Path(sys.argv[1]).resolve();dst=Path(sys.argv[2]).resolve()
assert src!=dst and not dst.exists(),"use a new isolated output directory"
sites=[0x1490e01,0x1490e29,0x1490e79,0xe47c15,0xe47c28,0xe47c45,0xe47c51,0xe47c9c,0xe47ca5,0xe47cb3,0x179aa44,0x179aa92,0x179aa98,0x16c659a,0x16c65a4]
found={};outputs={}
for f in sorted(src.glob('*.s')):
 text=f.read_text(); original=text
 for site in sites:
  tag=re.compile(r'^.*// 0x'+format(site,'x')+r':.*$',re.M)
  matches=list(tag.finditer(text))
  if not matches:continue
  assert len(matches)==1 and site not in found,hex(site)
  found[site]=f.name
  hook=f'    stp x0, x30, [sp, #-16]!\n    movz x0, #{site&65535}\n    movk x0, #{site>>16}, lsl #16\n    bl lift_fixed720_stub\n    ldp x0, x30, [sp], #16\n'
  text=tag.sub(lambda m:hook+m.group(),text)
 if text!=original:outputs[f.name]=(text,hashlib.sha256(original.encode()).hexdigest())
assert len(found)==len(sites),{'missing':[hex(s) for s in sites if s not in found]}
dst.mkdir(parents=True)
for name,(text,sha) in outputs.items():(dst/name).write_text(text)
(dst/'receipt.json').write_text(json.dumps({'input':str(src),'sites':{hex(k):v for k,v in found.items()},'sha256':{k:v[1] for k,v in outputs.items()}},indent=2))
print('isolated changed chunks',len(outputs),'sites',len(found))
