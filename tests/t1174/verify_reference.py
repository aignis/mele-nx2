"""Pin the reference selected by T1171; no writes to integration/me1."""
from pathlib import Path
import argparse,hashlib,json,subprocess
p=argparse.ArgumentParser();p.add_argument('--producer',type=Path,default=Path('/home/icasula/e1-spin-fastpath/src'));p.add_argument('--expected-commit',required=True);p.add_argument('--t1171-receipt',type=Path,required=True);p.add_argument('--out',type=Path,required=True);a=p.parse_args();assert not a.out.exists()
head=subprocess.check_output(['git','-C',str(a.producer),'rev-parse','integration/me1'],text=True).strip();assert head==a.expected_commit,'integration/me1 is not the selected reference'
fields={}
for name in ['runtime/switch/source/lift_cpp_core.cpp','runtime/switch/source/lift_cpp_core_model.h','runtime/switch/source/lift_cpp_core_adapter.S','runtime/switch/source/lift_cpp_core_select.c']:
 value=subprocess.run(['git','-C',str(a.producer),'show',head+':'+name],capture_output=True);fields[name]=hashlib.sha256(value.stdout).hexdigest() if value.returncode==0 else None
a.out.write_text(json.dumps(dict(task='T1174',selected_reference=head,producer=str(a.producer),t1171_receipt=str(a.t1171_receipt),t1171_receipt_sha256=hashlib.sha256(a.t1171_receipt.read_bytes()).hexdigest(),source_sha256=fields,scope='Read-only producer branch identity. E2 must still record effective linked corpus/library/NRO hashes and destination checks; this does not certify an existing receipt schema.'),indent=2)+'\n');print('REFERENCE PINNED',head)
