from pathlib import Path
import collections,re,json,hashlib
root=Path('/home/icasula/e2-t1214-profiler/out/t1214/corpus')
out=Path(__file__).parent
counts=collections.Counter();sites=collections.defaultdict(list);files=[]
watch=set('ADD SUB ADC SBB CMP INC DEC NEG AND OR XOR TEST SHL SHR SAR SHLD SHRD ROL ROR RCL RCR XADD CMPXCHG CMPSB CMPSW CMPSD CMPSQ SCASB SCASW SCASD SCASQ UCOMISS COMISS UCOMISD COMISD VUCOMISS VCOMISS VUCOMISD VCOMISD FCOMI FCOMIP FUCOMI FUCOMIP LAHF SAHF PUSHFQ POPFQ JP JNP SETP SETNP CMOVP CMOVNP FCMOVU FCMOVNU PTEST VPTEST POPCNT BEXTR ANDN BLSI BLSR BLSMSK BZHI TZCNT LZCNT PCMPESTRI PCMPISTRI'.split())
paths=list(sorted(root.glob('code_*.s')))
# Regenerated replacements contain the complete original object functions.
paths=[p for p in paths if p.name not in ['code_008.s','code_111.s']]+[out.parent.parent/'127-cpu-jumptables/t1511/generated/code_000.s',out.parent.parent/'126-cpu-jumptable/generated/code_000.s']
for p in paths:
 h=hashlib.sha256();n=0
 with p.open('rb') as f:
  for line in f:
   h.update(line);m=re.search(rb'// 0x([0-9a-f]+): (?:Prefix\(0x[0-9a-f]+\) )*(\w+)',line)
   if not m:continue
   op=m[2].decode();counts[op]+=1;n+=1
   if op in watch and len(sites[op])<8:sites[op].append(dict(file=str(p),pc='0x'+m[1].decode()))
 files.append(dict(file=str(p),sha256=h.hexdigest(),instructions=n))
assert files
(out/'inventory.json').write_text(json.dumps(dict(root=str(root),scope='Effective 127 static decoded comments: baseline minus code_008/code_111 plus complete T1511/T1490 replacement assembly. Not dynamic reachability or CFG flag liveness proof.',files=files,counts=counts,sites=sites),indent=2))
print('inventory',len(files),'objects',sum(counts.values()),'instructions', {k:counts[k] for k in ['LAHF','SAHF','PUSHFQ','POPFQ','JP','JNP','SETP','SETNP','CMOVP','CMOVNP','FCMOVU','FCMOVNU']})
