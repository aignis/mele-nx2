"""Seal partial CPU delivery without authorizing a runtime policy implicitly."""
from pathlib import Path
import json,hashlib,subprocess
r=Path(__file__).resolve().parents[2];o=r/'out/t72_cpu';sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
v=json.loads((o/'final/verify.json').read_text());assert v['objects']==466 and v['hooks']==15
banks=json.loads((o/'banks/results.json').read_text());assert len(banks)==12 and all(x['returncode']==0 for x in banks)
negative=json.loads((o/'final/boundaries/negative.json').read_text());assert negative['returncode']==-5
assert not subprocess.check_output(['git','-C',str(r),'diff','885e9288','--','renderer'])
evidence={str(p):sha(p) for p in [o/'final/corpus.json',o/'final/verify.json',o/'banks/results.json',o/'final/boundaries/results.json',o/'final/boundaries/negative.json',o/'config-difference.json']}
receipt=dict(status='WAITING_HLE_POLICY_NOT_READY_FOR_E2_LINK',base='885e92889c517e24e5069126df3cbdaa8ea9ae30',source_commit=subprocess.check_output(['git','-C',str(r),'rev-parse','HEAD'],text=True).strip(),branch=subprocess.check_output(['git','-C',str(r),'branch','--show-current'],text=True).strip(),corpus_objects=466,corpus_rsp=str(o/'final/switch-corpus.rsp'),checks=v,banks=banks,evidence=evidence,runtime_pending=True,runtime_recipe=str(r/'tests/t72_cpu/runtime.py'),corpus_recipe=str(r/'tests/t72_cpu/corpus.py'),pending=['Select effective72 HLE or corrected80b veto before runtime compilation','Compile and audit dependent ABI3 runtime, including fixed720 stub','Seal final delivery for E2'],NRO=False,FTP=False,new_measurement=False,physical_validation=False)
(o/'delivery-pending.json').write_text(json.dumps(receipt,indent=2));print('PARTIAL_SEALED runtime blocked on explicit policy selection')
