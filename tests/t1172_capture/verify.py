"""Verify a real pre-dispatch capture; does not infer GPU success or failure cause."""
import hashlib,json,re,sys
from pathlib import Path
p=Path(sys.argv[1]);journal=Path(sys.argv[2]).read_text(errors='replace')
assert (p/'complete').read_bytes()==b'1\n'
files={}
for line in (p/'hashes').read_text().splitlines():
 name,algorithm,digest,_,size=line.split();assert re.fullmatch(r'[a-z0-9.-]+',name) and algorithm=='sha1'
 data=(p/name).read_bytes();assert len(data)==int(size) and hashlib.sha1(data).hexdigest()==digest
 files[name]=hashlib.sha256(data).hexdigest()
meta=(p/'metadata.txt').read_text();value=lambda key:re.search(r'^'+key+r' (.+)$',meta,re.M).group(1)
ordinal=int(value('ordinal'));tick=int(value('preparation_tick'))
assert re.search(r'T1141_CPU ordinal='+str(ordinal)+r' phase=preparation event=returned tick='+str(tick)+r' result_available=1 result=0(?:\n|$)',journal)
assert re.search(r'T1172_INTERVAL seq=\d+ op=inputs_durable a='+str(ordinal)+r' b='+str(tick)+r'(?:\n|$)',journal)
# Identity comparison is deliberately strict; the caller supplies this run's session journal.
assert value('build') in journal and value('run') in journal
print(json.dumps(dict(status='VALID PRE-DISPATCH INPUTS ONLY',build=value('build'),run=value('run'),program=value('program'),ordinal=ordinal,key=value('key'),variant=value('variant'),effective_spirv_sha256=files['effective.spv'],preparation_tick=tick,files_sha256=files,cause='NOT ESTABLISHED',concurrent_CPU_writers='not frozen',Horizon='requires physical capture and execution'),indent=2))
