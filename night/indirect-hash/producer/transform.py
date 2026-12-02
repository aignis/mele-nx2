"""Deterministic sealed N02 -> immutable full-width hash accelerator."""
import hashlib,json,re,struct,sys
from pathlib import Path
INPUT='05d43782ea4f68e432c517ac3d46060bbd0a4452fcb75313428fb813869aead6'
MASK=(1<<64)-1
SEARCH='''    uint64_t hash = ((rip ^ (rip >> 12)) * UINT64_C(0x9e3779b97f4a7c15)) >> 46;
    for (unsigned probe = 0; probe < 16; ++probe) {
        uint32_t slot = recomp_dispatch_index[hash];
        if (!slot) return 0;
        if (recomp_dispatch_rows[slot - 1].guest_addr == rip)
            return (void *)recomp_dispatch_rows[slot - 1].fn;
        hash = (hash + 1) & UINT64_C(262143);
    }
'''
def bucket(k):return (((k^(k>>12))*0x9e3779b97f4a7c15)&MASK)>>46
def index(keys):
 assert len(set(keys))==len(keys),'duplicate keys'
 assert len(keys)<262144
 slots=[0]*262144;probes=[]
 for i,k in enumerate(keys):
  assert 0<=k<=MASK
  h=bucket(k);n=1
  while slots[h]:h=(h+1)&262143;n+=1;assert n<=262144
  slots[h]=i+1;probes.append(n)
 assert sorted(v for v in slots if v)==list(range(1,len(keys)+1))
 return slots,probes
def transform(p,o):
 raw=Path(p).read_bytes();assert hashlib.sha256(raw).hexdigest()==INPUT
 s=raw.decode();rows=re.findall(r'\{ 0x([0-9a-f]+)ull, \(void \(\*\)\(void\)\)(_fn_0x[0-9a-f]+) \}',s)
 keys=[int(k,16) for k,_ in rows];assert len(keys)==75320 and all(a<b for a,b in zip(keys,keys[1:]))
 mapping=''.join(f'{int(k,16):016x} {f}\n' for k,f in rows)
 assert hashlib.sha256(mapping.encode()).hexdigest()=='c3122cf80ddc15fadf0b7b6e851afbd249e25c79e2f0c101e94394810c7cefec'
 slots,probes=index(keys);payload=struct.pack('<262144I',*slots)
 assert hashlib.sha256(payload).hexdigest()=='52cc7702bd0d60a2dc3b0216541067b6db7f4cb3f0b39370ce6aaa2d8e31c5b5'
 longest=run=0
 for v in slots+slots:
  run=run+1 if v else 0;longest=max(longest,run)
 assert longest==15 and max(probes)==12
 table='static const uint32_t recomp_dispatch_index[262144] = {\n'+''.join('    '+','.join(map(str,slots[i:i+16]))+',\n' for i in range(0,len(slots),16))+'};\n'
 anchor='void *recomp_lookup_guest(uint64_t rip) {';assert s.count(anchor)==1
 s=s.replace(anchor,table+anchor);anchor='    size_t lo = 0, hi = recomp_dispatch_count;';assert s.count(anchor)==1
 s=s.replace(anchor,SEARCH+anchor);Path(o).write_text(s)
 return dict(rows=len(rows),index_sha256=hashlib.sha256(payload).hexdigest(),max_hit_probes=max(probes),longest_cluster=longest,mapping_sha256=hashlib.sha256(mapping.encode()).hexdigest(),input_sha256=INPUT,output_sha256=hashlib.sha256(s.encode()).hexdigest(),structural_absent_proof='Only actual row full uint64 equality returns a pointer. No deletions, same insertion/probing order; empty means absent; bounded exhaustion executes original binary search. Applies to every uint64 input; finite tests do not enumerate all 2^64.')
if __name__=='__main__':
 info=transform(sys.argv[1],sys.argv[2]);Path(sys.argv[2]+'.transform.json').write_text(json.dumps(info,indent=2)+'\n')
