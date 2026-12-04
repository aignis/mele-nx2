"""Summarize bounded CP telemetry. Never interprets old V3 +120 as time."""
import collections,json,pathlib,sys
p=pathlib.Path(sys.argv[1]);data=json.loads(p.read_text());frames={}
for counters in data['frames']:
 f=dict(counters);rows=[r for r in data['rows'] if r['frame']==f['frame']]
 f['active_ns']=sum(r['ns'] for r in rows)
 f['unattributed_opcode_ns']=sum(r['ns'] for r in rows if r['opcode']==257)
 f['unattributed_ticket_ns']=sum(r['ns'] for r in rows if r['ticket']==0)
 f['active_ns_per_draw']=f['active_ns']/f['draws'] if f['draws'] else None
 f['by_ticket']={};f['by_route_opcode']={}
 for r in rows:
  key=str(r['ticket']);f['by_ticket'][key]=f['by_ticket'].get(key,0)+r['ns']
  key=f"{r['route']}:{r['opcode']}";f['by_route_opcode'][key]=f['by_route_opcode'].get(key,0)+r['ns']
 frames[f['frame']]=f
out={'clock':data['clock'],'frames':frames,'lost_detail_chunks':data['lost_detail_chunks'],'unattributed_table_ns':data['unattributed_table_ns'],'instrumentation_ns':data['instrumentation_ns'],'scope':data['scope'],'limits':['ns_per_draw is total active CP divided by emitted draw calls, not isolated GPU draw latency.','Opcode 257 is outside a packet; ticket 0 lacks a known binding. Unattributed dimensions overlap and must not be added.','Instrumentation_ns excludes lock acquisition and detail copying/hashing/writer cost; measure total ON/OFF wall separately.','Frame counter follows the existing RV_FRAME/Flip hook; the first bucket may be a partial frame.','Counters cover executed guest register setters and emitted draw API calls; helper pipeline creation is excluded.']}
dest=pathlib.Path(sys.argv[2]) if len(sys.argv)>2 else p.with_suffix('.summary.json');dest.write_text(json.dumps(out,indent=2)+'\n')
print(dest)
