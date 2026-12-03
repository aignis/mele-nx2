"""Windows setup: decode the exact fixture through the recovered Go emitter."""
from pathlib import Path
import subprocess,json,re,argparse,hashlib,sys
D=Path(__file__).resolve().parent;W=D.parents[1];R=Path('V:/masseffect/me1-sw2')
p=argparse.ArgumentParser();p.add_argument('--out',type=Path,required=True);a=p.parse_args();O=a.out.resolve();O.mkdir(parents=True,exist_ok=False)
subprocess.run(['C:/Program Files/Go/bin/go.exe','build','-mod=vendor','-trimpath','-o',str(O/'selected.exe'),'./cmd/selected'],cwd=D.parent/'t2548/historical',check=True)
(O/'known.json').write_text(json.dumps([0xe90700]))
for entry,file in [(0x1753e10,'code_386.s'),(0xe90700,'code_245.s')]:
 source=R/'out/t2354-f41/sources'/file;assert hashlib.sha256(source.read_bytes()).hexdigest()==json.loads((D/'fixture.json').read_text())[file];t=source.read_text();k=t.index(f'_fn_0x{entry:x}:');e=t.find('\n.globl ',k);raw=t[k:e];P=O/hex(entry);P.mkdir()
 (P/'original.s').write_text(raw);pcs=[dict(PC=int(pc,16),Text=txt) for pc,txt in re.findall(r'// (0x[0-9a-f]+): (.*)',raw)];(P/'pcs.json').write_text(json.dumps(pcs))
 subprocess.run([str(O/'selected.exe'),str(R/'out/wt-yield/out/lift/guest_image.bin'),str(P/'pcs.json'),str(P),str(O/'known.json')],check=True)
sys.path.insert(0,str(D));from generate import generate;generate(O)
from assembly import generate;generate(O)
# Existing dispatch implementation and header, byte-for-byte; no provider simulation.
for name in ['dispatch_guest.S','guest_context_asm.h']:(O/name).write_bytes((R/'out/t2000-thor-f1a'/name).read_bytes())
commit=subprocess.check_output(['git','rev-parse','HEAD'],cwd=W,stderr=subprocess.DEVNULL).decode().strip()
sources=[]
for name in subprocess.check_output(['git','ls-files','tests/t2575','tests/t2548'],cwd=W,stderr=subprocess.DEVNULL).decode().splitlines():
 blob=subprocess.check_output(['git','show',commit+':'+name],cwd=W,stderr=subprocess.DEVNULL);h=hashlib.sha256(blob).hexdigest();assert h==hashlib.sha256((W/name).read_bytes()).hexdigest(),name;sources.append(dict(path=name,sha256=h))
(O/'source.json').write_text(json.dumps(dict(commit=commit,sources=sources),indent=2));print(O)
