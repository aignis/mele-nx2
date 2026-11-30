from pathlib import Path
import json,struct,hashlib,subprocess
R=Path(__file__).resolve().parents[2];O=R/'out/t1446';B=Path('/home/icasula/e2-t1422-compose122/runtime/switch/build-122-memory-recovery-ME1')
def sections(p):
 x=p.read_bytes();a=struct.unpack_from('<Q',x,40)[0];size,n,si=struct.unpack_from('<HHH',x,58);hs=[struct.unpack_from('<IIQQQQIIQQ',x,a+i*size) for i in range(n)];h=hs[si];names=x[h[4]:h[4]+h[5]];result={}
 for h in hs:
  name=names[h[0]:].split(b'\0',1)[0].decode()
  if h[2]&2:result[name]=(h[1],h[5],hashlib.sha256(x[h[4]:h[4]+h[5]]).hexdigest() if h[1]!=8 else '')
 return result
results=[]
for c in json.loads((O/'compile-commands.json').read_text()):
 n=Path(c[c.index('-o')+1]).name;source=R/'tests/t1446/baseline'/Path(c[c.index('-c')+1]).name
 if not source.exists():continue
 dest=O/'baseline'/n;dest.parent.mkdir(exist_ok=True);cmd=c.copy();cmd[cmd.index('-c')+1]=str(source);cmd[cmd.index('-o')+1]=str(dest)
 if '-MF' in cmd:cmd[cmd.index('-MF')+1]=str(dest)+'.d'
 p=subprocess.run(cmd,capture_output=True,text=True);(dest.parent/(n+'.log')).write_text(p.stdout+p.stderr);assert not p.returncode,p.stderr
 a,b=sections(B/n),sections(dest);diff=sorted(s for s in a.keys()|b.keys() if a.get(s)!=b.get(s));assert not diff,(n,diff)
 results.append({'object':n,'sections_equal':True,'base_sha256':hashlib.sha256((B/n).read_bytes()).hexdigest()})
(O/'baseline-equivalence.json').write_text(json.dumps(results,indent=2)+'\n');print('PASS exact 122 executable/data/BSS sections:',len(results))
