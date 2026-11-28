"""Select exact emitted register-only blocks, without substituting their implementation."""
from pathlib import Path
import re,json,hashlib
r=Path(__file__).resolve().parents[2];out=r/'out/t832';out.mkdir(parents=True,exist_ok=True)
found={}
for p in sorted(Path('/home/icasula/me1-permanent/switch-two-core-corpus/b1/sources').glob('code_*.s')):
 text=p.read_text();blocks=re.split(r'    // (0x[0-9a-f]+: [^\n]+)\n',text)
 for i in range(1,len(blocks),2):
  desc=blocks[i];op=desc.split(': ',1)[1].split()[0]
  if op not in ('ADC','SBB','INC','DEC','SHL','SHR','SAR','LAHF','SAHF','PUSHFQ','POPFQ'):continue
  operand=desc.split(': ',1)[1].split()[1].strip(',')
  if not re.fullmatch(r'(?:R(?:[ABCD]X|[SB]P|[SD]I|[89]|1[0-5])|E(?:[ABCD]X|[SB]P|[SD]I)|[ABCD][XHL]|[SB]P|[SD]I|R(?:[89]|1[0-5])[DWB])',operand):continue
  width=64 if operand.startswith('R') and not operand.endswith(('D','W','B')) else 32 if operand.startswith('E') or operand.endswith('D') else 8 if operand.endswith(('H','L','B')) else 16
  key=f'{op}{width}'
  if key in found:continue
  body=blocks[i+1].split('\nL_')[0]
  # Restrict to a single straight-line block, only its exact TLS helper can call out.
  if re.search(r'^\s*(?:L_|\.|b(?:\.\w+)?\s|cbz\s|cbnz\s|tbz\s|tbnz\s|ret\s|br\s)',body,re.M):continue
  if any(s.strip().startswith('bl ') and s.strip()!='bl _recomp_guest_context_v2' for s in body.splitlines()):continue
  # No guest memory, only production PF/AF stores and balanced helper stack frame.
  addresses=re.findall(r'\[([^]]+)\]',body)
  if any(not a.startswith(('sp,','x6, #0x9c','x6, #0x9d')) for a in addresses):continue
  if not body.strip():continue
  found[key]={'body':body,'description':desc,'source':str(p),'source_sha256':hashlib.sha256(text.encode()).hexdigest()}
 if all(f'{op}{width}' in found for op in ('ADC','SBB','INC','DEC') for width in (8,16,32,64)):break
(out/'real-fixtures.json').write_text(json.dumps(found,indent=2))
assert all(f'{op}{width}' in found for op in ('ADC','SBB') for width in (8,16,32,64)),list(found)
print('REAL selected',list(found))
