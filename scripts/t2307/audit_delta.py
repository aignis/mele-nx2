"""Apply the existing F2 ISA auditor to every actual changed input object."""
from pathlib import Path
import subprocess,json,hashlib,concurrent.futures
R=Path('/mnt/v/masseffect/me1-sw2');E=R/'out/t2301-registry-diagnostic/isa-evidence-t2307';audit=R/'out/133-savedata-names-isa/audit.py'
assert hashlib.sha256(audit.read_bytes()).hexdigest()=='0c40c3f946e7d863f2bb951fa408d0171466e9a19cee81f743f4b6405913984c'
changes=json.loads((E/'changed-input-binding.json').read_text())
def run(row):
 i,item=row;p=Path(item['path']);assert hashlib.sha256(p.read_bytes()).hexdigest()==item['sha256'];target=E/('object-%02d.json'%i)
 subprocess.run(['python3',str(audit),str(p),str(target)],stdout=subprocess.DEVNULL,check=True)
 scan=json.loads(target.read_text());assert scan['elf']==str(p) and not scan['prohibited'] and not scan['observed_sme_sve'],item['owner']
 return scan['decoded_words']
with concurrent.futures.ThreadPoolExecutor(2) as pool:counts=list(pool.map(run,enumerate(changes)))
print('DELTA_OBJECTS_PASS',len(changes),'decoded_words',sum(counts))
