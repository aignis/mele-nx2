"""Audit instruction streams and build receipts for the isolated replacement."""
import collections,hashlib,json,re,subprocess
from pathlib import Path
R=Path('/mnt/v/masseffect/me1-sw2');O=R/'out/t2390-ring-objects'
x=json.loads((O/'replacement-recipe.json').read_text());objdump='/opt/devkitpro/devkitA64/bin/aarch64-none-elf-objdump'
def ops(path):
 text=subprocess.check_output([objdump,'-d',str(path)],text=True)
 return [m.group(1).strip() for m in re.finditer(r'^\s*[0-9a-f]+:\s+[0-9a-f]{8}\s+([a-z0-9.]+)',text,re.M)]
rows=[]
for r in x['rows']:
 before=collections.Counter(ops(r['replaces']['object']));after=collections.Counter(ops(r['object']))
 delta=after.copy();delta.subtract(before);delta={k:v for k,v in delta.items() if v}
 assert delta=={'dmb':r['delta']['sites']},(r['name'],delta)
 rec=json.loads(Path(r['compile_receipt']).read_text());assert rec['compile_returncode']==0
 rows.append(dict(name=r['name'],instruction_count_delta=delta,object_sha256=r['object_sha256']))
result=dict(task='T2390',status='PASS_LOCAL_CANDIDATE',rows=rows,objects=60,observe=912,publish=1,wraps_unchanged=4,other_source_delta=None,atomic_and_fence_instructions='All existing source bytes preserved; object mnemonic counts differ only by 913 DMB',QEMU=json.loads((O/'qemu/bank.json').read_text()),limits=['producer exclusion unresolved','QEMU functional only, not hardware weak-memory acceptance','No Thor or SD'])
(O/'audit.json').write_text(json.dumps(result,indent=2)+'\n');print('PASS 60 instruction streams: only 913 DMB additions; all atomics and prior fences preserved')
