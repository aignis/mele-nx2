from pathlib import Path
import hashlib,json,subprocess,re
root=Path('/mnt/v/masseffect/me1-sw2/out'); src=root/'126-jumptable-savedata-prepared'; out=root/'126-jumptable-savedata-isa'; uw=root/'t1417-unwinder-nosve'
def sha(p): return hashlib.sha256(p.read_bytes()).hexdigest()
r=json.loads((uw/'receipt.json').read_text()); identity=json.loads((src/'identity-effective.json').read_text())
archive=uw/'libgcc.a'; obj=uw/'unwind-dw2.o'
assert sha(archive)==r['private_sha256']==identity['effective_archives'][str(archive)]
member=subprocess.check_output(['/opt/devkitpro/devkitA64/bin/aarch64-none-elf-ar','p',str(archive),'unwind-dw2.o'])
assert hashlib.sha256(member).hexdigest()==sha(obj)==r['object_sha256']
dis=subprocess.check_output(['/usr/bin/llvm-objdump-19','-d',str(obj)],text=True)
(out/'unwinder.dis').write_text(dis)
hits=[line for line in dis.splitlines() if re.search(r'\b(?:cntd|rdvl|addvl|addsvl|ptrue|smstart|smstop)\b|\bz[0-9]+\.[bhsdq]\b|\bp[0-9]+\.[bhsd]\b',line)]
assert not hits,hits
maplines=[line.strip() for line in (src/'126-jumptable-savedata-ME1.map').open() if str(archive)+'(unwind-dw2.o)' in line]
assert maplines
(out/'unwinder-binding.json').write_text(json.dumps(dict(status='PASS',archive=str(archive),archive_sha256=sha(archive),object_sha256=sha(obj),member_exact=True,sve_sme_observations=hits,map_references=len(maplines),scope='Exact accepted replacement member; full linked image checked separately by audit.py.'),indent=2)+'\n')
print('PASS unwinder archive/member binding; no SVE/SME observations')
