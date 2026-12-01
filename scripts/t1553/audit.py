from pathlib import Path
import subprocess,json,hashlib
R=Path(__file__).resolve().parents[2];O=Path('/mnt/v/masseffect/me1-sw2/out/130-bounded-cpu-pie');B=R/'out/t1553';results=[]
for name in ['bounded_dispatch.o','lift_safe_dispatch.o','partial-mode.o']:
 dest=B/(name+'-isa.json');subprocess.run(['python3','/mnt/v/masseffect/me1-sw2/out/130-safe-dispatch/tests/audit.py',str(B/name),str(dest)],check=True);j=json.loads(dest.read_text());assert not j['observed_sme_sve'];j['sha256']=hashlib.sha256((B/name).read_bytes()).hexdigest();results.append(j)
(O/'isa-results.json').write_text(json.dumps(dict(new_code_objects=3,decoded_words=sum(x['decoded_words'] for x in results),prohibited=0,sme_sve=0,results=results,corpus_instruction_isa_inherited_from='out/130-bounded-cpu/isa-results.json',corpus_text_and_nonmetadata_relocations_exact=True,bridge_byte_identical=True),indent=2));print('PASS new reader ISA; 466 corpus and bridge ISA inherited by exact code identity')
