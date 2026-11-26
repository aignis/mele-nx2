"""Read the existing T409 GPU readbacks/registers and frozen capture; no guest execution."""
from pathlib import Path
import json,subprocess,collections,re
root=Path(__file__).resolve().parents[2];bank=root/'bank';out=bank/'t420';out.mkdir(exist_ok=True)
states=[]
for draw in range(36):
 p=bank/'stencil-female'/('draw-%04d-regs.bin'%draw)
 text=subprocess.check_output([str(bank/'decode2'),str(p)],text=True);row={'draw':draw,'decoded':text}
 for face in ['front','back']:
  m=re.search(face+r'\(ref=(\d+) mask=(\d+) write=(\d+) opval=(\d+) func=(\d+) ops=(\d+),(\d+),(\d+)\)',text)
  if m:row[face]=dict(zip(['stencilRef','compareMask','writeMask','opVal','compareOp','failOp','passOp','depthFailOp'],map(int,m.groups())))
 f=p.with_name('draw-%04d-stencil.bin'%draw)
 if f.exists():row['gpu_stencil_histogram']=dict(collections.Counter(f.read_bytes()))
 states.append(row)
m=json.loads(Path('/home/icasula/e3-t130-bank/renders/shepard-female/manifest.json').read_text())
with open(m['capture'],'rb') as f:f.seek(72+0x7b5d0000);initial=dict(collections.Counter(f.read(1920*1080)))
r={'states':states,'initial_guest_stencil_first_2073600_bytes':initial,'interpretation':{'draw27':'Always, AddWrap/SubWrap on depth pass; Keep on depth fail','draw28_33':'Equal ref=0, mask=255, write=255, Invert on depth pass, backface disabled','draw34':'NotEqual ref=0, Keep all ops','draw35':'Equal ref=0, mask=255, write=255, Keep all ops','swap':'255 and 1 both nonzero; both fail Equal(0). Inverting draws cannot repair rejected nonzero pixels.','clear':'DB_STENCIL_CLEAR_ENABLE=0 at draws0-35. Initial guest stencil and GPU readbacks draws0-15 are already zero; no residual stale stencil demonstrated.'}}
(out/'stencil-audit.json').write_text(json.dumps(r,indent=2));print('stencil audit saved')
