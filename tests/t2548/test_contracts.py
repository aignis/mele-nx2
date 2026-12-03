"""Meaningful fail-closed and deterministic-generation checks; no device access."""
from pathlib import Path
import tempfile,shutil,json,sys,hashlib
from generate import adapt,generate
O=Path(sys.argv[1]);sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
with tempfile.TemporaryDirectory(prefix='t2548-contract-') as name:
 T=Path(name)
 for n in ['original.s','instructions.json']:shutil.copyfile(O/n,T/n)
 adapt(T)
 for n in ['core.cpp','adapter.S','candidate.s','contracts.json']:assert sha(T/n)==sha(O/n),n
 rows=json.loads((T/'instructions.json').read_text());rows[0]['Op']='CALL';(T/'instructions.json').write_text(json.dumps(rows))
 try:adapt(T)
 except ValueError as e:assert 'unreviewed pilot opcode CALL' in str(e)
 else:raise AssertionError('unsupported instruction accepted')
 bad=T/'bad-source.s';bad.write_text((O/'original.s').read_text()+'\nnop\n')
 try:generate(T,bad)
 except AssertionError:pass
 else:raise AssertionError('unidentified source accepted')
print('PASS deterministic core/adapter/selector/contracts; unsupported CALL and source mismatch rejected')
