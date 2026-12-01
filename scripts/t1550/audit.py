from pathlib import Path
import subprocess,json,re,hashlib,time,concurrent.futures
R=Path(__file__).resolve().parents[2];O=Path('/mnt/v/masseffect/me1-sw2/out/130-bounded-cpu');B=R/'out/t1550';D=B/'isa';D.mkdir(exist_ok=True)
while not (O/'corpus-binding.json').exists():time.sleep(2)
rows=json.loads((O/'corpus-binding.json').read_text());paths=[Path(x['object']) for x in rows]+[B/'bounded_dispatch.o',B/'bounded_dispatch_guest.o']
def job(p):
 words=0;bad=[];sve=[]
 proc=subprocess.Popen(['/usr/bin/llvm-objdump-19','-d',str(p)],stdout=subprocess.PIPE,text=True)
 for line in proc.stdout:
  if re.match(r'^\s*[0-9a-f]+:\s+[0-9a-f]{8}\s',line):words+=1
  if re.search(r'\bmrs\b.*\btpidr_el0\b|\b(?:axflag|xaflag|cntvct_el0|gcspr_el0|tpidr2_el0)\b',line.lower()):bad.append(line.strip())
  if re.search(r'\b(?:smstop|smstart|addsvl|cntd)\b|\b(?:z[0-9]+|p[0-9]+|za)\.',line.lower()):sve.append(line.strip())
 assert proc.wait()==0
 row=dict(object=str(p),sha256=hashlib.sha256(p.read_bytes()).hexdigest(),decoded_words=words,prohibited=bad,sme_sve=sve)
 (D/(p.name+'.json')).write_text(json.dumps(row));assert not bad and not sve,(p,bad[:2],sve[:2]);return row
results=[]
with concurrent.futures.ThreadPoolExecutor(max_workers=6) as pool:
 for row in pool.map(job,paths):
  results.append(row)
  if len(results)%50==0:print('ISA',len(results),flush=True)
(O/'isa-results.json').write_text(json.dumps(dict(objects=len(results),decoded_words=sum(r['decoded_words'] for r in results),prohibited=0,sme_sve=0,mode='full disassembly of all changed objects',results=results),indent=2));print('ISA PASS',len(results),flush=True)
