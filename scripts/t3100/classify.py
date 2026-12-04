"""Classify observed tickets without treating partial prefixes as complete submits."""
from pathlib import Path
import sys,json,hashlib,struct,subprocess,collections,importlib.util
W=Path(__file__).resolve().parents[2];G=['git','--git-dir=/mnt/v/masseffect/me1-sw2/.git'];REF='e0bbf1194cd731c5d4cba36b5a017d716d8d5b5b'
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def classifier():
 patch=subprocess.check_output(G+['show',REF+':scripts/t3065/backend.patch']);part=patch.decode().split('+++ b/renderer/base133/layers/01/t3065_submit_class.h\n')[1]
 header='\n'.join(l[1:] for l in part.splitlines() if l.startswith('+'))+'\n'
 b=Path('/tmp/me1-build/t3100');b.mkdir(parents=True,exist_ok=True);(b/'class.h').write_text(header)
 (b/'class.cpp').write_text('#include <cstddef>\n#include <vector>\n#include <iostream>\n#include "class.h"\nint main(){size_t n;while(std::cin>>n){std::vector<uint32_t>w(n);for(auto& x:w)std::cin>>x;std::cout<<T3065::Protected(w)<<"\\n";}}')
 subprocess.run(['clang++-19','-std=c++20','-O2',str(b/'class.cpp'),'-o',str(b/'class')],check=True)
 def protected(data):
  assert len(data)%4==0;w=struct.unpack('<'+'I'*(len(data)//4),data);s=str(len(w))+' '+' '.join(str(x) for x in w)+'\n';return subprocess.check_output([str(b/'class')],input=s,text=True).strip()=='1'
 return protected,dict(commit=REF,patch_sha256=hashlib.sha256(patch).hexdigest(),extracted_header_sha256=hashlib.sha256(header.encode()).hexdigest())
def events(path):
 b=Path(path).read_bytes();assert b[:7]==b'ME1CPv3' and struct.unpack_from('<I',b,8)[0]==3
 ep=struct.unpack_from('<Q',b,24)[0];pos=128;seq=0;groups={};end=None;chunks=0
 while pos<len(b):
  start=pos;h=b[pos:pos+160];assert len(h)==160;pos+=160;k,r=struct.unpack_from('<II',h);v=struct.unpack_from('<14Q',h,8);s,id,epoch,source,task,stream,ticket,address,va,count,aux,offset,total,n=v
  assert epoch==ep and s==seq+1;seq=s;d=b[pos:pos+n];assert len(d)==n and hashlib.sha256(d).digest()==h[128:160];pos+=n
  if k==14:
   assert end is None and pos==len(b) and n==128 and hashlib.sha256(b[:start]).digest()==d[96:128];reason,enq,written,dropped,attempted,frames=struct.unpack_from('<6Q',d);assert enq==written==chunks
   end=dict(reason=reason,enqueued=enq,written=written,dropped=dropped,attempted_events=attempted,frames=frames,reason_text=d[48:96].split(b'\0')[0].decode());continue
  chunks+=1
  e=groups.setdefault(id,dict(kind=k,route=r,source=source,task=task,stream=stream,ticket=ticket,address=address,va=va,count=count,aux=aux,total=total,data=bytearray(),sequence=s))
  assert (k,r,source,task,stream,ticket,address,va,count,aux,total)==tuple(e[z] for z in ['kind','route','source','task','stream','ticket','address','va','count','aux','total'])
  assert offset==len(e['data']) and offset+n<=total;e['data'].extend(d)
 assert end is not None
 for e in groups.values():assert len(e['data'])==e['total']
 return b,sorted(groups.values(),key=lambda e:e['sequence']),end

def analyze(path,provenance):
 protected,criterion=classifier();b,ev,end=events(path);digest=sha(path);assert digest==provenance['capture_sha256']
 rows=[]
 if any(e['kind']==30772 for e in ev):
  spec=importlib.util.spec_from_file_location('reader',W/'scripts/t3077/read.py');reader=importlib.util.module_from_spec(spec);spec.loader.exec_module(reader);strict=reader.read(path)
  for e in ev:
   if e['kind']!=30772:continue
   p=e['data'];version,id,frame,nd,nc,total,copied,flags,asc,external,ce,desc=struct.unpack_from('<12Q',p);checks=[];reasons=[]
   for k in range(desc):
    route,index,address,n,z,off=struct.unpack_from('<6Q',p,96+48*k);raw=p[off:off+z]
    if n!=z:reasons.append('incomplete_root_bytes');continue
    if route==1 and n:reasons.append('CCB_nonempty')
    if route==0:checks.append(protected(raw))
   if not nd:reasons.append('empty_submit')
   if any(not c for c in checks):reasons.append('DCB_outside_T3065_inline_class')
   if flags&2 or flags&4 or asc or external:reasons.append('live_or_unknown_dependency_not_excluded')
   if flags&~7 or flags&1 or copied!=total:reasons.append('unknown_flags_or_clipped')
   if not e['ticket']:reasons.append('ticket_missing')
   if strict['rows'][id-1]['wait_reasons']:reasons.extend('evidence_gate:'+r for r in strict['rows'][id-1]['wait_reasons'])
   rows.append(dict(ticket=e['ticket'],admission_id=id,frame=frame,complete_admission=True,overlap_candidate=not reasons,wait_reasons=sorted(set(reasons))))
  scene=strict['scene'];scope='sealed complete admission records; scene is declared, independent attestation supplied by provenance'
 else:
  # Older SEND has no original nd/nc. Connect each observed SEND through OWN address and BIND ticket.
  for ticket in sorted({e['ticket'] for e in ev if e['ticket']}):
   binds=[e for e in ev if e['kind']==3 and e['ticket']==ticket and e['address']];roots=[]
   for bind in binds:
    owns=[e for e in ev if e['kind']==2 and (e['address'],e['route'],e['count'])==(bind['address'],bind['route'],bind['count'])];assert len(owns)==1
    own=owns[0];sends=[e for e in ev if e['kind']==1 and (e['stream'],e['aux'],e['route'],e['count'])==(own['stream'],own['aux'],own['route'],own['count'])];assert len(sends)==1;send=sends[0];assert send['total']==send['count']*4
    data=bytes(send['data']);ok=protected(data) if send['route']==0 else not data
    first=struct.unpack_from('<I',data)[0] if data else None
    roots.append(dict(route=send['route'],send_sequence=send['sequence'],own_sequence=own['sequence'],bind_sequence=bind['sequence'],bytes=len(data),sha256=hashlib.sha256(data).hexdigest(),protected=ok,first_opcode=hex((first>>8)&255) if first is not None else None))
   reject=any(not x['protected'] for x in roots)
   rows.append(dict(ticket=ticket,observed_roots=roots,complete_admission=False,overlap_candidate=False if reject else None,wait_reasons=(['DCB_outside_T3065_inline_class'] if reject else [])+['original_submit_count_and_dependency_state_absent','capture_ended_'+end['reason_text']]))
  scene=provenance['scene'];scope='observed ticket roots only; original complete submit census unknown'
 return dict(task='T3100',capture=str(path),capture_sha256=digest,source_commit=b[48:88].rstrip(b'\0').decode(),criterion=criterion,scene=scene,scope=scope,provenance=provenance,transport=end,rows=rows,observed_tickets=len(rows),overlap_candidates=sum(e['overlap_candidate'] is True for e in rows),rejected_observed_tickets=sum(e['overlap_candidate'] is False for e in rows),complete_admission_count=sum(e['complete_admission'] for e in rows) if all(e['complete_admission'] for e in rows) else None,total_submits_in_scene=None,limits=['T3065 unchanged: inline marker DCB, empty CCB, no live dependency; no broader class inferred','Negative observed root excludes its ticket even in incomplete capture; positive eligibility requires complete admission evidence','No physical overlap or lifetime performance proof; unknown scene/total is never zero'])
if __name__=='__main__':
 p=Path(sys.argv[1]);prov=json.loads(Path(sys.argv[2]).read_text());result=analyze(p,prov);Path(sys.argv[3]).write_text(json.dumps(result,indent=2)+'\n');print(result['scope'],result['observed_tickets'],result['overlap_candidates'],result['rejected_observed_tickets'])
