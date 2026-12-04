"""Generate the evidence receipt after all eighteen complete windows exist."""
import csv
import hashlib
import json
from pathlib import Path
import sys

W=Path(__file__).resolve().parents[2];O=Path('V:/masseffect/me1-sw2/out/t3092');B=O/'combined'
summary=json.loads((B/'summary.json').read_text());assert summary['status']=='COMPLETE'
assert len(summary['pairs'])==8 and len(summary['controls'])==3
validation=json.loads((O/'bank/validation.json').read_text());assert validation['status']=='PASS_NATIVE_REENTRY_SAMPLES'
assert json.loads((O/'bank/native-started.json').read_text())['sha256']==hashlib.file_digest((O/'bank/native-bank').open('rb'),'sha256').hexdigest()
assert not summary['attribution']['missing_fields']
sha=lambda p:hashlib.file_digest(Path(p).open('rb'),'sha256').hexdigest()
with (B/'cpu-by-import.csv').open('w',newline='') as f:
    writer=csv.DictWriter(f,fieldnames=list(summary['attribution']['by_import'][0]));writer.writeheader();writer.writerows(summary['attribution']['by_import'])
paths=[O/'elf-ranges.json',O/'elf-imports.json',O/'ranges-test.json',O/'pilot/fields.json',O/'pilot/raw.perf',O/'bank/receipt.json',O/'bank/validation.json',O/'bank/fields.json',O/'bank/raw.perf',B/'capture.json',B/'summary.json',O/'pair8/startup-proof.json',O/'batch-v2/salvage/receipt.json',B/'cpu-by-import.csv']
capture=json.loads((B/'capture.json').read_text())
paths.extend(Path(w['run_dir'])/(w['stem']+'.perf') for w in capture['windows'] if w['mode']!='none')
paths.extend([O/'bank/native-bank',O/'bank/load-equivalence.json'])
receipt=dict(task='T3092',milestone=144,status='PASS_SAMPLING_WITH_PARTIAL_ATTRIBUTION',elf_sha256='7a8dacd62e526a9ea51b95b0f6fe5ab1981dfb465adab15ed7c627317903276c',
    native_validation=validation,paired_cpu_median_pct=summary['median_paired_cpu_pct'],paired_wall_median_pct=summary['median_paired_wall_pct'],paired_cpu_range=summary['paired_cpu_pct_range'],
    overhead_vs_controls=summary['cpu_overhead_vs_control_pct'],sample_coverage=summary['attribution']['sample_coverage'],period_coverage=summary['attribution']['period_coverage'],
    raw_samples=summary['attribution']['samples'],all_losses=sum(w.get('lost',0) for w in summary['windows']),destination_identified=None,
    interruption=dict(complete_pairs_preserved=7,repeated_pair=8,discarded_window=str(O/'batch-v2/15-8-raw.interrupted.perf'),reason='Local collector ended while guest remained live; resume PC endpoint failed after guest termination without runner-close proof. Cause unestablished. Pair8 repeated in a fresh exact-ELF/save session after typed geometry validation; all three controls kept.'),
    limits=summary['limits']+['Pair8 in second session; no single-session eight-pair claim.','DVFS endpoints recorded by mode; no clock-lock guarantee. No significant overhead or optimization claim inferred from near-zero paired median.'],
    evidence=[dict(path=str(p).replace('\\','/'),bytes=p.stat().st_size,sha256=sha(p)) for p in paths])
dest=W/'metadata/tasks/T3092/receipt.json';dest.parent.mkdir(parents=True,exist_ok=True);dest.write_text(json.dumps(receipt,indent=2)+'\n')
print(json.dumps({k:v for k,v in receipt.items() if k not in ['native_validation','evidence','limits']}))
