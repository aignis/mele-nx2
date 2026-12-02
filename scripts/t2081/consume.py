"""Consume T2074 without reclassification or equivalence execution; zero-site closure."""
from pathlib import Path
import json,hashlib,subprocess,sys
O=Path('V:/masseffect/me1-sw2/out/t2081-pf-pilot-final');T=O/'tools';T.mkdir(parents=True,exist_ok=True)
for n in ['selector.py','transport.py','reverse.py','test_selector.py']:
 (T/n).write_bytes(subprocess.check_output(['git','show','bc0f72a4daed27207e6d63fc945fe6329a7a3f4a:scripts/t2073/'+n]))
sys.path.insert(0,str(T));import selector as s
R=Path('V:/masseffect/me1-sw2/out');latest=R/'t2074';v=s.load(latest/'validation.json');r=s.load(latest/'readers.json');summary=r['summary']
for n,h in v['files'].items():assert s.sha(latest/n)==h,n
assert v['task']==summary['task']=='T2074' and summary['elf_sha256']==s.t.BASE_SHA
assert s.sha(R/'t1992-f1a/F1a-quota-no-profiler-ME1-nx2.elf')==s.t.BASE_SHA
assert summary['approved_sites']==[] and summary['approved_site_count']==v['approved_sites']==0,'Nonzero sites require explicit per-site certificates through selector; never auto-approve'
# Reuse existing selector to verify original inventory, range and bank identities. No bank execution.
previous=s.select(R/'t1992-f1a/F1a-quota-no-profiler-ME1-nx2.elf',R/'t2069/readers.json',R/'t2071/readers.json',R/'t2071/validation.json',R/'t2070-pf-range-equivalence/verification.json')
assert previous['approved_site_count']==0
result=dict(task='T2081',status='ZERO_APPROVED_NO_CANDIDATE',ready=False,candidate_created=False,base_elf_sha256=s.t.BASE_SHA,latest_inventory_sha256=s.sha(latest/'readers.json'),validation_sha256=s.sha(latest/'validation.json'),approved_site_count=0,excluded_functions=summary['excluded_functions'],candidate_1520_excluded=summary['candidate_1520_excluded'],remaining_witness=summary['remaining_witness'],witness_classes=summary['witness_classes'],evidence_hashes=v['files'],previous_selector_result=previous,equivalence_reexecuted=False,analysis_extended=False,Thor=False,FTP=False,tools_commit='bc0f72a4daed27207e6d63fc945fe6329a7a3f4a',reproduction='python scripts/t2081/consume.py',next_step='Only resume selection with explicit site approvals and all four existing gates; no exclusions relaxed.')
assert result['excluded_functions']==75320 and result['candidate_1520_excluded']
(O/'selection.json').write_text(json.dumps(result,indent=2));M=Path('metadata/t2081');M.mkdir(parents=True,exist_ok=True);(M/'selection.json').write_bytes((O/'selection.json').read_bytes());print(result['status'],result['remaining_witness'])
