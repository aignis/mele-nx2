from pathlib import Path
import subprocess,tempfile,json,hashlib,struct
Path('/tmp/me1-build').mkdir(exist_ok=True)
R=Path(__file__).resolve().parents[2];O=Path('/mnt/v/masseffect/me1-sw2/out/t2559');O.mkdir(exist_ok=True);B=Path(tempfile.mkdtemp(prefix='t2559-',dir='/tmp/me1-build'));rows=[]
def run(cmd,name):
 p=subprocess.run(list(map(str,cmd)),cwd=R,capture_output=True,text=True,timeout=60);(O/(name+'.log')).write_text(p.stdout+p.stderr);assert p.returncode==0,(name,p.stderr,p.stdout);rows.append(dict(name=name,command=list(map(str,cmd)),returncode=p.returncode));print(name+': PASS',flush=True)
run(['cc','-D_GNU_SOURCE','-std=c11','-O1','-g','-pthread','-Irenderer/base133/layers/01','-Iruntime/switch/source','scripts/t2559/bank.c','runtime/switch/source/lift_videocore_bridge.c','-Wl,--wrap=malloc,--wrap=free','-o',B/'bank'],'build')
run([B/'bank',B/'frame'],'hooks-writer');run(['c++','-std=c++20','-O1','-I.','scripts/t2546/reader_bank.cpp','-o',B/'reader'],'reader-build');run([B/'reader',B/'frame.partial'],'real-v2-reader')
data=(B/'frame.partial').read_bytes();(O/'frame.partial').write_bytes(data);pos=128;blobs={};reads=[];done=[]
while pos<len(data):
 typ,total=struct.unpack_from('<II',data,pos);nd=struct.unpack_from('<I',data,pos+40)[0];p=pos+64+nd*8;submit=struct.unpack_from('<Q',data,pos+24)[0];q=struct.unpack_from('<I',data,pos+32)[0]
 if typ==1:
  id,va,n=struct.unpack_from('<3Q',data,p);b=data[p+64:p+64+n];assert hashlib.sha256(b).digest()==data[p+32:p+64];blobs[id]=(va,b)
 if typ==3:
  site,packet,n,id=struct.unpack_from('<4Q',data,p);reads.append((submit,q,site,packet,*blobs[id]))
 if typ==7:done.append((submit,q,struct.unpack_from('<Q',data,p)[0]))
 pos+=total
assert [(s,q,site,off,va,struct.unpack('<2I',b)[1]) for s,q,site,off,va,b in reads]==[(1,1,1,0,0x500,0xaaaa),(1,1,2,0,0x600,0x1111),(2,1,1,0,0x500,0xbbbb),(2,1,2,0,0x600,0x2222)]
assert done==[(1,1,1),(2,1,2)]
(O/'tests.json').write_text(json.dumps(dict(status='PASS_HOOKS_WRITER_READER_CONTROLLED_DECODER_GPU',tests=rows,reads=[list(x[:5])+[x[5].hex()] for x in reads],done=done,limits=['E1 callback ABI driven by controlled backend/decoder/GPU','Unresolved IB/resource reads fail coverage','No real reproduction or complete publication']),indent=2)+'\n')
