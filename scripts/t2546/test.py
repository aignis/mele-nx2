"""Full linked replay temporal A/B and strict rejection, no effective backend claim."""
from pathlib import Path
import hashlib,json,struct,subprocess,tempfile
R=Path(__file__).resolve().parents[2];O=Path('/mnt/v/masseffect/me1-sw2/out/t2546');B=Path(tempfile.mkdtemp(prefix='test-',dir='/tmp/me1-build/t2546'));exe=O/'me1_replay-linux'
rows=[]
def run(name,args,code,needle):
 p=subprocess.run([str(exe),*map(str,args)],capture_output=True,text=True,timeout=30)
 output=p.stdout+p.stderr;(O/(name+'.log')).write_text(output)
 assert p.returncode==code and needle in output,(name,p.returncode,output[-1500:])
 rows.append(dict(name=name,args=list(map(str,args)),returncode=p.returncode,needle=needle));print(name+': PASS',flush=True);return output
# Independently exercise publication failure/cancellation with the C writer.
cmd=['cc','-std=c11','-O1','-Iruntime/switch/source','scripts/t2546/writer_bank.c','-o',str(B/'writer')]
subprocess.run(cmd,cwd=R,check=True)
p=subprocess.run([str(B/'writer'),str(B)],capture_output=True,text=True)
assert p.returncode==0,p.stdout+p.stderr
(O/'writer-run.log').write_text(p.stdout+p.stderr)
rows.append(dict(name='writer-close-publication-errors',compile_command=cmd,command=[str(B/'writer'),str(B)],returncode=p.returncode))
path=B/'bridge.me1cap'
p=subprocess.run([str(B.parent/'bridge'),str(path)],capture_output=True,text=True);assert p.returncode==0,p.stdout+p.stderr
(O/'bridge-run.log').write_text(p.stdout+p.stderr)
data=Path(str(path)+'.partial').read_bytes();(O/'bridge-temporal.me1cap.partial').write_bytes(data)
assert not path.exists()
out=run('bridge-A-B-empty-CCB',['--check-temporal',str(path)+'.partial'],0,'TEMPORAL_OK pairs=3 ccb_snapshots=2 complete=0 backend_executed=0 graphics_executed=0')
expected=[struct.pack('<2I',0xc0001000,v) for v in [0xaaaa,0x1111,0xbbbb,0x2222,0xbbbb]]
for i,b in enumerate(expected):assert f'RETAINED owner={i} sha256={hashlib.sha256(b).hexdigest()}' in out
for name in ['no-END','truncated','blob-corrupt','version-reuse','unknown-ref','bad-dependency','bad-END-digest','complete-no-coverage']:
 b=bytearray(data);off=128;events=[]
 while off<len(b):
  typ,total=struct.unpack_from('<2I',b,off);nd=struct.unpack_from('<I',b,off+40)[0];events.append((typ,off,total,off+64+nd*8));off+=total
 end=events[-1];blob=[e for e in events if e[0]==1];submit=[e for e in events if e[0]==2]
 needle='CAPTURE_REJECT'
 if name=='no-END':b=b[:end[1]];needle='missing v2 END'
 elif name=='truncated':b=b[:-1]
 elif name=='blob-corrupt':b[blob[0][3]+64]^=1;needle='BLOB digest mismatch'
 elif name=='version-reuse':struct.pack_into('<Q',b,blob[2][3]+24,1);needle='BLOB identity'
 elif name=='unknown-ref':struct.pack_into('<Q',b,submit[0][3]+8,999);needle='BLOB reference'
 elif name=='bad-dependency':struct.pack_into('<Q',b,submit[0][1]+64,999);needle='dependency'
 elif name=='bad-END-digest':b[end[3]+48]^=1;needle='END/count/digest'
 elif name=='complete-no-coverage':struct.pack_into('<Q',b,end[3]+32,1);needle='completeness without coverage'
 file=B/(name+'.cap');file.write_bytes(b);run(name,['--check-temporal',file],1,needle)
run('partial-normal-rejected',['--headless',str(path)+'.partial'],1,'incomplete v2 coverage')
# Construct all event schemas and explicit interthread edges. A synthetic fixture,
# never offered as backend/physical coverage evidence.
records=[];blobs=0;subs=0
header=bytearray(data[:128])
def event(t,p,thread=1,submit=0,deps=None):
 seq=len(records)+1
 if deps is None:deps=[seq-1] if seq>1 else []
 h=struct.pack('<IIQQQIIIIQQ',t,64+8*len(deps)+len(p),seq,thread,submit,0,0,len(deps),0,len(p),0)
 records.append(h+b''.join(struct.pack('<Q',d) for d in deps)+p);return seq
for i,b in enumerate(expected[:4]):
 blobs+=1;event(1,struct.pack('<4Q',blobs,0x1000 if i%2==0 else 0x2000,len(b),blobs)+hashlib.sha256(b).digest()+b)
event(2,struct.pack('<3Q',1,1,2),submit=10);subs+=1
event(3,struct.pack('<5Q',925,42,2,1,2),thread=2,submit=10)
r=event(4,struct.pack('<4Q',0x1000,8,0,0),thread=2)
event(4,struct.pack('<4Q',0x1000,8,1,r),thread=2)
event(5,struct.pack('<4Q',0x5000,32,7,1))
event(6,struct.pack('<3Q',0,123,1))
event(7,struct.pack('<3Q',1,0,0),thread=2,submit=10)
event(7,struct.pack('<3Q',1,22,1),thread=2,submit=10)
event(2,struct.pack('<3Q',1,3,4),submit=11);subs+=1
def finish():
 prefix=bytes(header)+b''.join(records)
 end=struct.pack('<6Q',len(records),blobs,subs,1,0,0)+hashlib.sha256(prefix).digest()
 event(8,end);return bytes(header)+b''.join(records)
file=B/'all-events.cap';file.write_bytes(finish());run('all-events-multithread',['--check-temporal',file],0,'TEMPORAL_OK pairs=2')
# Complete coverage declaration still cannot route into the legacy flattened renderer.
b=bytearray(file.read_bytes());struct.pack_into('<Q',b,24,255);pos=len(b)-80;struct.pack_into('<Q',b,pos+24,255);struct.pack_into('<Q',b,pos+32,1)
end_start=pos-72;b[pos+48:]=hashlib.sha256(b[:end_start]).digest();file=B/'complete-schema.cap';file.write_bytes(b)
run('complete-refuses-legacy',['--headless',file],1,'backend consumer hooks pending')
run('complete-schema-diagnostic',['--check-temporal',file],0,'complete=1 backend_executed=0')
# Reuse the nine existing complete-executable v1 checks against the new binary.
s=(R/'scripts/t2536/test_full.py').read_text();s=s.replace("O=Path('/mnt/v/masseffect/me1-sw2/out/t2536')","O=Path('/mnt/v/masseffect/me1-sw2/out/t2546')");s=s.replace("Path('/tmp/me1-build/t2536/full/fixtures')","Path('/tmp/me1-build/t2546/v1-fixtures')");exec(compile(s,'v1-regression','exec'),{})
(O/'temporal-tests.json').write_text(json.dumps(dict(status='PASS_TEMPORAL_FORMAT_DIRECT_PM4_ONLY',tests=rows,binary_sha256=hashlib.sha256(exe.read_bytes()).hexdigest(),bridge_fixture_sha256=hashlib.sha256(data).hexdigest(),limits=['CP blocked by stub only; not Liverpool','CCB identities and bytes checked, no CE execution','No GPU/IB/resource hook or physical capture; R0 open','Complete-schema fixture is synthetic, coverage flags are not runtime evidence']),indent=2)+'\n')
