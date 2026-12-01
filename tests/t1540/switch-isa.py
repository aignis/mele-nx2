from pathlib import Path
import subprocess,json,hashlib
T=Path(__file__).parent;O=T.parent;D=O/'objects-test-only';D.mkdir(exist_ok=True)
cc='/opt/devkitpro/devkitA64/bin/aarch64-none-elf-gcc';results=[]
for case in json.loads((T/'scenario-definitions.json').read_text()):
 src=T/('case-'+case['name'])/'guest.S';proof=json.loads((src.parent/'comparison.json').read_text());assert proof['status']=='PASS'
 obj=D/(src.parent.name+'.o');log=D/(src.parent.name+'.isa.json')
 cmd=[cc,'-c','-mcpu=cortex-a78c+crypto','-fPIE','-mtp=soft','-DLIFT_SAFE_DISPATCH=1',str(src),'-o',str(obj)]
 subprocess.run(cmd,check=True)
 subprocess.run(['python3',str(O.parent/'127-cpu-jumptables/t1511/audit.py'),str(obj),str(log)],check=True,stdout=subprocess.DEVNULL)
 r=json.loads(log.read_text());assert not r['prohibited'] and not r['observed_sme_sve']
 results.append(dict(object=obj.name,sha256=hashlib.sha256(obj.read_bytes()).hexdigest(),words=r['decoded_words'],command=cmd))
(T/'isa-summary.json').write_text(json.dumps(dict(status='PASS',objects=results,words=sum(r['words'] for r in results),scope='Only changed translated fixture objects; no whole NRO claim'),indent=2))
print('Switch / ISA PASS',len(results),'objects',sum(r['words'] for r in results),'words')
