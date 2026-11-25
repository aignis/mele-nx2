from pathlib import Path
import re,json,subprocess,hashlib,sys
r=Path(__file__).resolve().parents[2];o=Path(sys.argv[1]);o.mkdir(exist_ok=False)
a=Path('/home/icasula/e3-t5-f952-20261123/upstream/src/video_core/buffer_cache/buffer_cache.cpp');b=Path(sys.argv[2])
command=['python3','-B',str(r/'scripts/t65_pause_readback.py'),str(a),str(o/'upstream.cpp')]
p=subprocess.run(command,capture_output=True,text=True);(o/'transform.log').write_text(p.stdout+p.stderr);assert not p.returncode,p.stderr
sig='void BufferCache::DownloadBufferMemory(Buffer& buffer, VAddr device_addr, u64 size) {'
def extract(t):
 funcs=[];start=0
 while (i:=t.find(sig,start))>=0:
  j=i+len(sig);level=1
  while level:
   if t[j]=='{':level+=1
   elif t[j]=='}':level-=1
   j+=1
  funcs.append(t[i:j]);start=j
 return funcs
def normalize(f):return re.sub(r'\s+','',re.sub(r'//[^\n]*','',f))
x=extract((o/'upstream.cpp').read_text());y=extract(b.read_text());assert len(x)==1 and len(y)==2 and normalize(x[0])==normalize(y[-1])
result=dict(command=command,rc=p.returncode,upstream_source=str(a),upstream_sha256=hashlib.sha256(a.read_bytes()).hexdigest(),generated_sha256=hashlib.sha256((o/'upstream.cpp').read_bytes()).hexdigest(),vulkan_generated_sha256=hashlib.sha256(b.read_bytes()).hexdigest(),functions=[len(x),len(y)],pc_callback_equivalent=True)
(o/'results.json').write_text(json.dumps(result,indent=2)+'\n');print('upstream=1 dual=2 PC callback equivalent PASS')
