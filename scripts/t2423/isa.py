"""Audit only the new code_124; reuse unchanged F4 receipts at final composition."""
from pathlib import Path
import hashlib,json,subprocess,sys
from elf import inspect
R=Path('/mnt/v/masseffect/me1-sw2');O=R/'out/t2423-audio-order';sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
def read(p):return json.loads(Path(p).read_text())
r=read(O/'replacement-recipe.json');row=r['rows'][0];p=Path(row['object']);h=sha(p);assert h==row['object_sha256']
a=R/'out/133-savedata-names-isa/audit.py';assert sha(a)=='0c40c3f946e7d863f2bb951fa408d0171466e9a19cee81f743f4b6405913984c'
out=O/(h+'.isa.json');subprocess.run([sys.executable,str(a),str(p),str(out)],check=True)
s=read(out);assert s['decoded_words']>0 and not s['prohibited'] and not s['observed_sme_sve']
c=inspect(p);old=inspect(row['replaces']['object']);assert not c['raw_forbidden_hits'];assert c['relocation_types']==old['relocation_types'] and c['relocation_count']==old['relocation_count']
assert sha(p)==h
result=dict(task='T2423',status='PASS_NEW_OBJECT_ONLY_FINAL_BINDING_PENDING',path=str(p),sha256=h,auditor_sha256=sha(a),inspector_sha256=sha(Path(__file__).with_name('elf.py')),audit_result=str(out),audit_result_sha256=sha(out),decoded_words=s['decoded_words'],reference_object=row['replaces']['object'],reference_sha256=row['replaces']['object_sha256'],replacement_recipe_sha256=sha(O/'replacement-recipe.json'),**c,limits=['Only new code_124 audited; remaining inputs reuse T2422 only by exact hash','Final ELF/NRO input selection, resolved relocations/veneers/LOAD and guards pending','No physical weak-memory proof or performance acceptance'])
(O/(h+'.coverage.json')).write_text(json.dumps(result,indent=2)+'\n');(O/'isa.json').write_text(json.dumps(result,indent=2)+'\n');print('PASS new object',s['decoded_words'],'words',c['relocation_count'],'relocations')
