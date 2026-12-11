"""Strict R0V3 transport reader plus complete-admission classification (T3077)."""
from pathlib import Path
import hashlib,json,struct,sys
SESSION,ADMISSION,END=30771,30772,14
def inline(data):
 if len(data)%4:return False
 w=struct.unpack('<'+'I'*(len(data)//4),data);i=0
 while i<len(w):
  h=w[i]
  if h>>30==2:i+=1;continue
  if h>>30!=3 or ((h>>8)&255)!=0x10:return False
  c=(h>>16)&0x3fff;n=c+2
  if n>len(w)-i:return False
  tag=w[i+1]
  if tag==0x68750001:
   if not c or c*2>(n-2)*4:return False
  elif tag!=0x68750002 or not c:return False
  i+=n
 return bool(w)
def read(path):
 b=Path(path).read_bytes();assert b[:7]==b'ME1CPv3' and struct.unpack_from('<I',b,8)[0]==3
 assert struct.unpack_from('<I',b,12)[0]==128 and struct.unpack_from('<Q',b,16)[0]==160
 epoch=struct.unpack_from('<Q',b,24)[0];pos=128;seq=0;groups={};end=None;chunks=0
 while pos<len(b):
  start=pos;h=b[pos:pos+160];assert len(h)==160,'truncated record header';pos+=160
  kind,route=struct.unpack_from('<II',h);v=struct.unpack_from('<14Q',h,8)
  s,id,ep,source,task,stream,ticket,address,va,count,aux,offset,total,n=v
  assert ep==epoch and s==seq+1,'sequence/epoch discontinuity';seq=s
  payload=b[pos:pos+n];assert len(payload)==n and hashlib.sha256(payload).digest()==h[128:160],'payload truncated/hash mismatch';pos+=n
  if kind==END:
   assert end is None and pos==len(b) and n==128 and offset==0 and total==128
   reason,enqueued,written,dropped,events,frames=struct.unpack_from('<6Q',payload)
   assert payload[96:128]==hashlib.sha256(b[:start]).digest(),'prefix hash mismatch'
   assert enqueued==written==chunks and dropped==0 and reason==0 and frames>=3,('incomplete/lossy transport',dict(reason=reason,enqueued=enqueued,written=written,dropped=dropped,frames=frames))
   end=dict(frames=frames,chunks=chunks,events=events);continue
  chunks+=1
  g=groups.setdefault(id,dict(kind=kind,route=route,ticket=ticket,aux=aux,total=total,payload=bytearray(),order=s))
  assert (kind,route,ticket,aux,total)==(g['kind'],g['route'],g['ticket'],g['aux'],g['total'])
  assert offset==len(g['payload']) and offset+n<=total,'missing/duplicate/overlapping chunk'
  g['payload'].extend(payload)
 assert end is not None,'missing sealed END'
 for g in groups.values():assert len(g['payload'])==g['total'],'incomplete event'
 assert len(groups)==end['events'],'event census mismatch'
 sessions=[g for g in groups.values() if g['kind']==SESSION];assert len(sessions)==1,'missing/ambiguous scene session'
 session=sessions[0];scene={}
 try:scene=json.loads(session['payload'])
 except (ValueError,UnicodeDecodeError):pass
 witness=all(isinstance(scene.get(k),str) and scene[k] for k in ['scene','save','camera','build','witness_sha256'])
 witness=witness and len(scene['witness_sha256'])==64 and all(c in '0123456789abcdef' for c in scene['witness_sha256'])
 rows=[]
 for g in sorted(groups.values(),key=lambda g:g['order']):
  if g['kind']!=ADMISSION:continue
  assert g['order']>session['order'] and len(g['payload'])>=96
  p=g['payload'];version,id,frame,nd,nc,total,copied,flags,asc,external,ce,desc=struct.unpack_from('<12Q',p)
  assert version==1 and id==len(rows)+1==g['aux'] and desc==nd+nc and nd<=256 and nc in (0,nd)
  base=96+desc*48;assert len(p)>=base and copied==len(p)-base
  streams=[];wanted=0;got=0;cursor=base;byte_class=True
  for k in range(desc):
   route,index,address,n,z,off=struct.unpack_from('<6Q',p,96+48*k)
   assert route==(0 if k<nd else 1) and index==(k if k<nd else k-nd)
   assert n%4==0 and z<=n and off==cursor and off+z<=len(p)
   streams.append(dict(route=route,index=index,guest=hex(address),admitted_bytes=n,captured_bytes=z,sha256=hashlib.sha256(p[off:off+z]).hexdigest()))
   if n and (z!=n or not inline(p[off:off+z])):byte_class=False
   wanted+=n;got+=z;cursor+=z
  assert wanted==total and got==copied and cursor==len(p)
  reasons=[]
  if not witness:reasons.append('scene_witness_missing_or_invalid')
  if not g['ticket']:reasons.append('no_committed_ticket')
  if not nd:reasons.append('empty_submit')
  if flags&1 or copied!=total:reasons.append('capture_clipped')
  if flags&2 or not byte_class:reasons.append('unknown_or_non_inline_dependencies')
  if flags&4 or asc or external or ce:reasons.append('CE_ASC_external_dependency_possible')
  if flags&~7:reasons.append('unknown_flags')
  rows.append(dict(id=id,frame=frame,ticket=g['ticket'],nd=nd,nc=nc,admitted_bytes=total,captured_bytes=copied,dependencies=dict(ce=ce,asc_seen=asc,external_gfx_seen=external,unknown=bool(flags&2)),eligible=not reasons,wait_reasons=reasons,streams=streams))
 return dict(status='SEALED_ADMISSION_PREFIX_ONLY',epoch=epoch,scene=scene,scene_attribution='declared witness; not independently verified Normandy',transport=end,submits=len(rows),eligible=sum(r['eligible'] for r in rows),rows=rows,limits='Roots at admission only; no transitive guest resource lifetime proof. Eligibility is restricted to inline markers. Frame is admission interval between existing present marks, not displayed GPU frame.')
if __name__=='__main__':
 try:result=read(sys.argv[1])
 except (AssertionError,ValueError,struct.error) as error:result=dict(status='INELIGIBLE_TRACE',eligible=None,error=str(error),path=sys.argv[1])
 out=json.dumps(result,indent=2)+'\n'
 if len(sys.argv)>2:Path(sys.argv[2]).write_text(out)
 else:print(out)

 if result['status']=='INELIGIBLE_TRACE':raise SystemExit(1)
