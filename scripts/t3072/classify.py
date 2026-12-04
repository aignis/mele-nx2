"""Read-only PM4 inventory: classify captured root streams, never infer submit boundaries."""
from pathlib import Path
import collections,hashlib,json,struct,sys,subprocess
R=Path(sys.argv[1]);O=Path(sys.argv[2]);O.mkdir(parents=True,exist_ok=True)
def sha(b):return hashlib.sha256(b).hexdigest()
def classify(data):
 if len(data)%4:return dict(eligible=False,reason='unaligned_bytes')
 words=struct.unpack('<'+'I'*(len(data)//4),data);i=0;ops=collections.Counter();reason=None
 while i<len(words):
  h=words[i];typ=h>>30
  if typ==2:i+=1;continue
  if typ!=3:return dict(eligible=False,reason='invalid_packet_type',opcodes=dict(ops))
  count=(h>>16)&0x3fff;n=count+2;op=(h>>8)&255;ops[hex(op)]+=1
  if n>len(words)-i:return dict(eligible=False,reason='truncated_packet',opcodes=dict(ops))
  tag=words[i+1]
  if op!=0x10:reason=reason or 'opcode_outside_inline_markers:'+hex(op)
  elif tag==0x68750001:
   if not count or count*2>(n-2)*4:reason=reason or 'invalid_marker_size'
  elif tag!=0x68750002 or not count:reason=reason or 'nop_payload_outside_marker_class'
  i+=n
 return dict(eligible=bool(words) and reason is None,reason=reason or ('empty' if not words else None),packets=sum(ops.values()),opcodes=dict(ops))
def capture(p):
 out=dict(path=str(p),bytes=p.stat().st_size,mtime_ns=p.stat().st_mtime_ns,scene='UNVERIFIED; filename/frame ordinal is not a Normandy witness',complete_submit_count=None)
 with p.open('rb') as f:
  header=f.read(24);out['header_sha256']=sha(header)
  if len(header)!=24 or header[:8]!=b'ME1FRAME':return dict(out,error='not_ME1FRAME_v1')
  version,n,nr,reserved=struct.unpack('<4I',header[8:]);out.update(version=version,descriptor_count=n,range_count=nr)
  if version!=1 or n>10000 or nr>10000:return dict(out,error='unsupported_header')
  raw=f.read(32*n)
  if len(raw)!=32*n:return dict(out,error='truncated_descriptors')
  out['descriptor_sha256']=sha(raw);desc=list(struct.iter_unpack('<4Q',raw));ranges=[]
  for _ in range(nr):
   b=f.read(16)
   if len(b)!=16:return dict(out,error='truncated_range_header')
   a,z=struct.unpack('<2Q',b);off=f.tell()
   if off+z>out['bytes']:return dict(out,error='truncated_range_payload')
   ranges.append((a,z,off));f.seek(z,1)
  out['container_exact_length']=f.tell()==out['bytes'];streams=[]
  for index,(da,dz,ca,cz) in enumerate(desc):
   for kind,a,z in [('dcb',da,dz),('ccb',ca,cz)]:
    if not z:continue
    row=dict(descriptor=index,kind=kind,address=hex(a),bytes=z)
    q=next((x for x in ranges if x[0]<=a and a+z<=x[0]+x[1]),None)
    if not q:row['classification']=dict(eligible=False,reason='root_bytes_not_covered')
    elif z>16*1024*1024:row['classification']=dict(eligible=False,reason='root_exceeds_batch_budget')
    else:
     f.seek(q[2]+a-q[0]);data=f.read(z);row['sha256']=sha(data);row['classification']=classify(data)
    streams.append(row)
  out['streams']=streams;out['snapshot_descriptor_eligibility']=[dict(index=i,eligible=bool(dz) and not cz and all(s['classification']['eligible'] for s in streams if s['descriptor']==i),reason='CCB_nonempty' if cz else next((s['classification']['reason'] for s in streams if s['descriptor']==i and not s['classification']['eligible']),None)) for i,(da,dz,ca,cz) in enumerate(desc)]
 return out
paths=subprocess.check_output(['rg','--files','--hidden','-g','*.me1cap','-g','!**/.git/**',str(R/'out'),str(R/'data'),str(R/'dist')],text=True).splitlines()
# Include historical full_capture snapshots by explicit names, without treating backups as fresh runs.
paths+=list(map(str,(R/'out/gnm').glob('frame.me1cap.*')))
rows=[capture(Path(p)) for p in sorted(set(paths))]
raw=[]
for p in sorted((R/'out/gnm').glob('*.pm4')):b=p.read_bytes();raw.append(dict(path=str(p),bytes=len(b),sha256=sha(b),classification=classify(b),complete_submit=False))
streams=[s for r in rows for s in r.get('streams',[])];reasons=collections.Counter(s['classification']['reason'] for s in streams if not s['classification']['eligible'])
summary=dict(task='T3072',status='INSUFFICIENT_COMPLETE_NORMANDY_SUBMIT_CAPTURE',capture_files=len(rows),parsed_containers=sum('streams' in r for r in rows),root_streams=len(streams),root_streams_syntactically_eligible=sum(s['classification']['eligible'] for s in streams),root_wait_reasons=dict(reasons),root_opcode_packets=dict(collections.Counter({k:sum(s['classification'].get('opcodes',{}).get(k,0) for s in streams) for k in sorted({k for s in streams for k in s['classification'].get('opcodes',{})})})),root_streams_with_opcode={k:sum(k in s['classification'].get('opcodes',{}) for s in streams) for k in sorted({k for s in streams for k in s['classification'].get('opcodes',{})})},raw_dcb_files=len(raw),raw_dcb_eligible=sum(x['classification']['eligible'] for x in raw),normandy_verified_complete_submits=None,normandy_verified_eligible_submits=None,patch_expanded=False,missing=['Normandy save/camera/scene witness linked to capture interval','Original submit-call ID, original count and complete DCB/CCB arrays with pairing; declaration that count was not clamped','No-loss/drop/truncation evidence and start/end boundaries; per-frame collected spans are not original calls','Snapshot at admission and global dependency state including CE/ASC/external producer history; flip-time memory is potentially post-consumption'],limits=['Counts describe snapshot roots, not original complete submit calls or frequency in Normandy','Hashes cover headers/descriptors/root streams; multi-GB capture files not fully hashed','No new frequent protected class selected or bank extension without complete capture evidence'])
(O/'inventory.json').write_text(json.dumps(dict(summary=summary,captures=rows,raw_dcb=raw),indent=2)+'\n');print(json.dumps(summary,indent=2))
