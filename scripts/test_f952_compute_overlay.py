"""Deterministic generation negatives and byte-equivalence, with no GPU execution."""
from pathlib import Path
import argparse,hashlib,json,re,subprocess,shutil
from f952_compute_cache_overlay import generate
from f952_checked_source import CheckedSource,sub_once,AUDIT
from f952_compute_overlay_checks import verify_effective
p=argparse.ArgumentParser();p.add_argument('--out',type=Path,required=True);p.add_argument('--arm',type=Path);p.add_argument('--arm-stage-audit',type=Path);a=p.parse_args()
r=Path(__file__).resolve().parents[1];s=r/'out/e3-nonsparse-source/coherent';o=a.out.resolve();assert r/'out' in o.parents
# Freeze old generator directly from the committed PC source; production untouched.
old=subprocess.check_output(['git','-C',str(r),'show','4a027f2:scripts/f952_compute_cache_overlay.py'],text=True)
namespace={'__name__':'previous_overlay'};exec(compile(old,'4a027f2:overlay','exec'),namespace)
namespace['generate'](r,s,o/'before')
AUDIT.clear();generate(r,s,o/'after');stages=list(AUDIT)
assert stages
if a.arm_stage_audit:stages+=json.loads(a.arm_stage_audit.read_text())
files=[]
for after in sorted((o/'after').rglob('*')):
 if not after.is_file():continue
 before=o/'before'/after.relative_to(o/'after')
 assert before.read_bytes()==after.read_bytes(),str(after)
 files.append(dict(relative=str(after.relative_to(o/'after')),sha256=hashlib.sha256(after.read_bytes()).hexdigest(),identical=True))
negatives=[]
for i,stage in enumerate(stages):
 raw=stage['input'];pattern=stage['pattern'];replacement=stage['replacement']
 if stage['kind']=='literal':
  needle=pattern
  missing=str.replace(raw,needle,'',1)
  duplicate=raw+'\n'+needle
  apply=lambda text:CheckedSource(text,stage['label']).replace(pattern,replacement)
 else:
  match=re.search(pattern,raw);assert match
  missing=raw[:match.start()]+raw[match.end():]
  duplicate=raw+'\n'+match.group(0)
  apply=lambda text:sub_once(pattern,replacement,CheckedSource(text,stage['label']))
 for name,changed,expected in [('missing',missing,'got 0:'),('duplicate',duplicate,'got 2:')]:
  try:apply(changed)
  except ValueError as error:
   assert expected in str(error),str(error)
   negatives.append(dict(stage=i,kind=stage['kind'],label=stage['label'],mutation=name,reason=str(error),rejected=True))
  else:raise AssertionError(f'silent replacement: {i} {name}')
checks=verify_effective(a.arm if a.arm else o/'after')
# Verify that loss or duplication of each audited effective marker is rejected.
effective_negatives=[]
mutated=o/'effective-mutated'
shutil.copytree(a.arm if a.arm else o/'after',mutated,dirs_exist_ok=True,ignore=shutil.ignore_patterns('*.o','*.txt','*.json','*.sha256','*.elf','*.nro','*.map'))
from f952_compute_overlay_checks import RULES
for name,rel,needles in RULES:
 target=(a.arm if a.arm else o/'after')/rel
 raw=target.read_text(encoding='utf-8')
 for mutation in ['missing','duplicate']:
  text=str.replace(raw,needles[0],'',1) if mutation=='missing' else raw+'\n'+needles[0]
  assert text.count(needles[0]) in (0,2)
  copy=mutated/rel
  copy.write_text(text,encoding='utf-8')
  try:verify_effective(mutated)
  except ValueError as error:
   assert name in str(error),str(error)
  else:raise AssertionError(f'effective marker accepted: {name} {mutation}')
  finally:copy.write_text(raw,encoding='utf-8')
  effective_negatives.append(dict(name=name,mutation=mutation,count=text.count(needles[0]),rejected_by_checker=True))
summary=dict(reference_revision='4a027f2',gpu_executed=False,generator_stages=len(stages),generation_negatives=negatives,equivalent_files=files,effective_overlay_checks=checks,effective_marker_negatives=effective_negatives,limits='Generation/static guards only; altered source is the immediate pre-replacement transformation stage. No alternate HLE/copy/clear shader executed.')
(o/'results.json').write_text(json.dumps(summary,indent=2)+'\n')
print('OVERLAY_GATE_PASS stages',len(stages),'generation_negatives',len(negatives),'identical_files',len(files),'effective_checks',len(checks))
