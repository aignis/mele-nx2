"""Select exact emitted register-only blocks, without substituting their implementation."""
from pathlib import Path
import re,json,hashlib
from selector import accept
r=Path(__file__).resolve().parents[2];out=r/'out/t832';out.mkdir(parents=True,exist_ok=True)
found={}
source_manifest=json.loads(Path('/home/icasula/e1-t823-context77/out/t823/final/corpus.json').read_text())
if len(source_manifest)==465:source_manifest+=json.loads(Path('/home/icasula/e1-t823-context77/out/t823/final/synth.json').read_text())
assert len(source_manifest)==466
for row in source_manifest:
 p=Path(row['input'])
 if p.name=='guest_modules_synth.s':continue
 text=p.read_text();blocks=re.split(r'    // (0x[0-9a-f]+: [^\n]+)\n',text)
 for i in range(1,len(blocks),2):
  desc=blocks[i];op=desc.split(': ',1)[1].split()[0]
  if op not in ('ADC','SBB','INC','DEC','SHL','SHR','SAR','LAHF','SAHF','PUSHFQ','POPFQ'):continue
  operand=desc.split(': ',1)[1].split()[1].strip(',')
  if not re.fullmatch(r'(?:R(?:[ABCD]X|[SB]P|[SD]I|[89]|1[0-5])|E(?:[ABCD]X|[SB]P|[SD]I)|[ABCD][XHL]|[SB]P|[SD]I|R(?:[89]|1[0-5])[DWB])',operand):continue
  width=64 if operand.startswith('R') and not operand.endswith(('D','W','B')) else 32 if operand.startswith('E') or operand.endswith('D') else 8 if operand.endswith(('H','L','B')) else 16
  key=f'{op}{width}'
  if key in found:continue
  body=blocks[i+1].split('\nL_fn_')[0]
  if not accept(body):continue
  found[key]={'body':body,'description':desc,'source':str(p),'source_sha256':hashlib.sha256(text.encode()).hexdigest()}
 if all(f'{op}{width}' in found for op in ('ADC','SBB','INC','DEC') for width in (8,16,32,64)):break
(out/'real-fixtures.json').write_text(json.dumps(found,indent=2))
# Missing widths are reported for exact-emitter fixtures, never called game blocks.
(out/'missing-widths.json').write_text(json.dumps([f'{op}{width}' for op in ('ADC','SBB') for width in (8,16,32,64) if f'{op}{width}' not in found]))
print('REAL selected',list(found))
