# Run in WSL once E2 publishes out/t2971/receipt.json and check_nro.log.
import hashlib,json,struct,subprocess,sys
from pathlib import Path
ROOT=Path('/mnt/v/masseffect/me1-sw2');OUT=ROOT/'out/t2972'
OUT.mkdir(exist_ok=True)
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def executable(path):
 b=path.read_bytes();off=struct.unpack_from('<Q',b,40)[0];size,n=struct.unpack_from('<HH',b,58)
 result=[]
 for i in range(n):
  s=struct.unpack_from('<IIQQQQIIQQ',b,off+i*size)
  if s[1]==1 and s[2]&4:result.append((s[3],s[5],b[s[4]:s[4]+s[5]]))
 return result
prior=json.loads((ROOT/'out/t2963/audit.json').read_text());assert prior['status']=='PASS'
base=ROOT/'out/t2961/t2957-package.elf';assert sha(base)==prior['packaged_elf_sha256']
receipt=json.loads((ROOT/'out/t2971/receipt.json').read_text())
for a in receipt['artifacts']:assert sha(ROOT/a['path'])==a['sha256']
assert receipt['check_nro']=='PASS'
check=ROOT/'out/t2971/check_nro.log';assert 'RESULT: PASS' in check.read_text()
elf=ROOT/'out/t2971/t2957-package.elf';nro=ROOT/'out/t2971/t2957-probe.nro';blob=nro.read_bytes()
old=executable(base);new=executable(elf);identical=old==new
bindings=[]
for address,size,data in new:
 start=max(address,0x80);length=address+size-start
 if length>0:
  assert blob[start:start+length]==data[start-address:],('NRO binding mismatch',hex(start))
  bindings.append(dict(address=hex(start),bytes=length,sha256=hashlib.sha256(data[start-address:]).hexdigest()))
assert blob[:4]==new[0][2][:4]
full_audit=None
if not identical:
 source=subprocess.check_output(['git','-C',str(ROOT),'show','e904298f:scripts/t2963/audit.py'],text=True)
 source=source.replace("OUT=ROOT/'out/t2963'","OUT=ROOT/'out/t2972/full'").replace("'out/t2961/","'out/t2971/").replace("task='T2963'","task='T2972'").replace("out/t2963/inherited-inputs.json","out/t2972/full/inherited-inputs.json")
 path=OUT/'full_audit.py';path.write_text(source)
 subprocess.run([sys.executable,str(path)],check=True)
 full_audit=json.loads((OUT/'full/audit.json').read_text());assert full_audit['nro_sha256']==sha(nro)
result=dict(task='T2972',status='PASS',method='BYTE_IDENTICAL_EXECUTABLE_SECTIONS_TO_T2963' if identical else 'FULL_REAUDIT_DISTINCT_TEXT',nro_sha256=sha(nro),nro_bytes=nro.stat().st_size,elf_sha256=sha(elf),reference_elf_sha256=sha(base),reference_nro_sha256=prior['nro_sha256'],check_nro_sha256=sha(check),executable_sections_equal=identical,reference_executable_sha256=hashlib.sha256(b''.join(x[2] for x in old)).hexdigest(),candidate_executable_sha256=hashlib.sha256(b''.join(x[2] for x in new)).hexdigest(),nro_bindings=bindings,executable_bytes=sum(x[1] for x in new),baseline_audit_sha256=sha(ROOT/'out/t2963/audit.json'),full_audit=full_audit,scope='ISA only. All executable sections including startup; NRO text equality excludes rewritten noninstruction header fields 0x10..0x7f. Prior physical failure and separate functional review remain applicable.')
(OUT/'audit.json').write_text(json.dumps(result,indent=2)+'\n')
print(json.dumps({k:v for k,v in result.items() if k not in ['full_audit','nro_bindings']},indent=2))
