from pathlib import Path
import subprocess,tempfile,json,hashlib,struct
R=Path(__file__).resolve().parents[2];O=Path('/mnt/v/masseffect/me1-sw2/out/t2554');O.mkdir(exist_ok=True);B=Path(tempfile.mkdtemp(prefix='t2554-',dir='/tmp/me1-build'));rows=[]
def run(cmd,name):
 p=subprocess.run(list(map(str,cmd)),cwd=R,capture_output=True,text=True,timeout=60);(O/(name+'.log')).write_text(p.stdout+p.stderr);assert p.returncode==0,(name,p.stderr,p.stdout);rows.append(dict(name=name,command=list(map(str,cmd)),returncode=p.returncode));print(name+': PASS',flush=True)
base=['cc','-D_GNU_SOURCE','-std=c11','-O1','-g','-pthread','-Irenderer/base133/layers/01','-Iruntime/switch/source']
run(base+['scripts/t2554/sink_bank.c','-o',B/'sink'],'sink-build');run([B/'sink',B/'frame'],'sink-run')
run(base+['scripts/t2554/bridge_bank.c','runtime/switch/source/lift_videocore_bridge.c','-Wl,--wrap=malloc,--wrap=free','-o',B/'bridge'],'bridge-build');run([B/'bridge',B/'bridge-frame'],'bridge-reentrant-backend-hooks')
run(base+['scripts/t2536/bridge_bank.c','runtime/switch/source/lift_videocore_bridge.c','-Wl,--wrap=malloc,--wrap=free','-o',B/'old-bridge'],'off-regression-build');run([B/'old-bridge'],'off-regression')
run(['c++','-std=c++20','-O1','-I.', 'scripts/t2546/reader_bank.cpp','-o',B/'reader'],'reader-build')
for name in ['frame','bridge-frame']:
 file=B/(name+'.partial');run([B/'reader',file],name+'-real-v2-reader');data=file.read_bytes();(O/(name+'.partial')).write_bytes(data)
 pos=128;reads=done=0;values=[]
 while pos<len(data):
  typ,total=struct.unpack_from('<II',data,pos);nd=struct.unpack_from('<I',data,pos+40)[0];p=pos+64+nd*8
  if typ==1:
   n=struct.unpack_from('<Q',data,p+16)[0];assert hashlib.sha256(data[p+64:p+64+n]).digest()==data[p+32:p+64]
   if struct.unpack_from('<Q',data,p+8)[0]==0x2000:values.append(struct.unpack_from('<I',data,p+68)[0])
  if typ==3:reads+=1
  if typ==7:done+=1
  pos+=total
 if name=='frame':assert sorted(values)==sorted([i*100+j for i in [1,2] for j in range(20)]) and reads==40 and done==2
 else:assert reads==3 and done==3
 assert not (B/name).exists()
(O/'tests.json').write_text(json.dumps(dict(status='PASS_PARTIAL_SINK_ONLY',tests=rows,concurrent_read_versions=40,cp_done=2,limits=['Synthetic stabilized borrowed buffers; caller must prove stability','No actual backend/CP wiring or GPU coverage','Bounded 1024 submissions; overflow sticky','No complete capture publication']),indent=2)+'\n')
