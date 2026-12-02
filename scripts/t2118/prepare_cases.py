"""Prepare data cases from existing SRT regressions; no IR compatibility implementation."""
from pathlib import Path
import subprocess,re,json,hashlib
R=Path(__file__).resolve().parents[2];O=Path('V:/masseffect/me1-sw2/out/t2118-ir-contract');base='17feab403969d90aca6a0e206d6b1325fe2f4a70';p='third_party/shadps4_shader/tests/srt_reads.cpp'
b=subprocess.check_output(['git','-C',str(R),'show',base+':'+p]);s=b.decode();part=s[s.index('void ValueOperations()'):s.index('void BufferCopies()')];cases=[]
for op,a,bv,expected in re.findall(r'\{SrtOp::(\w+), (0x[0-9A-Fa-f]+u|\d+), (\d+), (\d+)\}',part):
 cases.append(dict(id='offset_'+op,source_anchor=p+':ValueOperations',op=op,a=int(a.rstrip('u'),0),b=int(bv),expected=int(expected),status='PENDING_REAL_PIPELINE'))
for name,anchor,requirement in [
 ('nested_pointers','ScalarAndPointers','Exact attempted read trace, pointer mask and stack restoration; omit StorePtr from candidate program.'),
 ('unmapped_read','FailedReads','Zero/null output, exact attempted addresses and no host raw-memory read.'),
 ('mapped_span','T2107/boundary.cpp','Reads require T8::Mapped and GuestToHost; crossing a mapping or overflow fails safely.'),
 ('unknown_phi','ir_contract.cpp','Distinct source Phi remains unknown unless upstream provenance and dominance prove a unique source.'),
 ('partial_emission','T2112/materialize.py','Unsupported second operand rolls back first operand bytecode; no descriptor partial writes.'),
 ('readconstbuffer_offset','T2111','ReadConstBuffer sharp_source dependencies flatten before consumers; no UD[0] fallback.'),
 ('repeat_draw_mutation','T2111','Same cached program by value; mutate descriptor backing between draws and observe fresh contents with stable prior ticket data.'),
 ('cache_version','T2111','Reject incompatible bytecode/resource metadata before execution.'),
 ('flatbuf_limit','T2112/materialize.py','Destination field cannot wrap to zero; unknown propagates to null descriptor.'),
 ('dominance_cfg','T2112/prerequisite.json','Exercise branch and loop provenance on the accredited CFG representation, not a synthetic API alias.')]:
 cases.append(dict(id=name,source_anchor=anchor,requirement=requirement,status='PENDING_REAL_PIPELINE'))
record=dict(task='T2118',base_commit=base,source_sha256=hashlib.sha256(b).hexdigest(),cases=cases,ready=False,scope='PREPARED_CASES_ONLY; baseline IR execution reported separately; standalone PASS does not satisfy pipeline gates',excluded_standalone_features=['StorePtr','LowerDynamicReadConst','direct-memory fast path','CopyBufferDwords','CollectIndices','CopyIndexedDwords'])
(O/'pipeline-cases.json').write_text(json.dumps(record,indent=2));print('prepared',len(cases),'pipeline cases')
