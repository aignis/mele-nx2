"""Reassess only saved T922 pair 1 with the unchanged strict comparator."""
import hashlib
import json
from pathlib import Path
import sys
ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT/'tests/t886'))
from equivalence import compare

def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()

def main():
    pair = ROOT/'out/t921/aa-frozen/pair-1'
    cases = [pair/'1', pair/'2']
    files = [p for c in cases for p in c.rglob('*') if p.is_file()]
    before = {str(p.relative_to(ROOT)): sha(p) for p in sorted(files)}
    result = compare(*cases)
    assert before == {str(p.relative_to(ROOT)): sha(p) for p in sorted(files)}, 'original evidence changed'
    evidence = dict(filter_status='FILTER_NOT_VALIDATED', equivalence='NOT_ASSESSED',
        source='T922 first A/A pair only', cases=[str(p) for p in cases],
        strict_result=result, original_sha256=before,
        binary_sha256=sha(Path('/home/icasula/e1-t933-game-root/out/t933/delivery/lift-host-t933')),
        windows_command_sha256=sha(ROOT/'out/t937/windows-command.ps1'),
        comparator_sha256=sha(ROOT/'tests/t886/equivalence.py'),
        signature_sha256=sha(ROOT/'tools/submit_signature.py'),
        limitations=result['limits']+[
            'MISMATCH rejects equivalence for this saved pair.',
            'Similar counts never certify equivalence.',
            'This offline pair does not validate the filter or Thor workload equivalence.',
            'No QEMU, compilation, device, FTP or installation executed.'])
    target=ROOT/'out/t937/filter-validation.json'
    target.write_text(json.dumps(evidence,indent=2)+'\n')
    receipt_path=ROOT/'out/t937/receipt.json'
    receipt=json.loads(receipt_path.read_text())
    assert receipt['equivalence']=='NOT_ASSESSED'
    assert receipt['binary_sha256']=='b38627a54c60c3c211ec7e73dbc828bc0585aa3063264806a1d6391a1c256274'
    receipt.update(filter_status='FILTER_NOT_VALIDATED',filter_validation=dict(
        path=str(target),sha256=sha(target),strict_status=result['status'],
        comparator_sha256=evidence['comparator_sha256'],limitations=evidence['limitations']),
        runner_sha256=sha(ROOT/'tests/t937/thor.py'))
    receipt_path.write_text(json.dumps(receipt,indent=2)+'\n')
    print(result['status'], result.get('checks'), 'original_files',len(files))

if __name__=='__main__': main()
