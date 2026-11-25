from pathlib import Path
import re,json,hashlib,sys
r=Path(__file__).resolve().parents[2];sys.path.insert(0,str(r))
from tools.rewrite_rbp_tso import symbolize_numeric_branches
source=Path(sys.argv[1]);output=Path(sys.argv[2]);dest=Path(sys.argv[3]);manifest=json.loads((output/'store-manifest.json').read_text());forms=manifest['forms']
call=re.compile(r'(?P<i>[ \t]*)stp x16, x17, \[sp, #-32\]!\n(?P=i)str x30, \[sp, #16\]\n(?P=i)bl (?P<symbol>_lift_guest_store_[a-f0-9]+)\n(?P=i)ldr x30, \[sp, #16\]\n(?P=i)ldp x16, x17, \[sp\], #32\n')
writer=re.compile(r'^\s*(st\w+|cas\w*|swp\w*|ld(?:add|clr|eor|set|smax|smin|umax|umin)\w*)\s+[^\n]*\[([^]\n]+)\]',re.M)
rows=[]
for file in manifest['rows']:
 name=file['file'];before=symbolize_numeric_branches((source/name).read_text());after=(output/name).read_text();calls=list(call.finditer(after));assert len(calls)==file['stores']
 assert not [m for m in writer.finditer(after) if not m[2].startswith('sp')],name
 # Canonicalize only store spelling; all other instructions/labels/directives must match.
 restored=call.sub(lambda m:m['i']+forms[m['symbol']]['instruction']+'\n',after)
 # Compare tokenized assembly, dropping indentation/spacing only (not opcodes/labels).
 tokens=lambda t:[re.sub(r'\s+','',l) for l in t.splitlines() if l.strip()]
 assert tokens(restored)==tokens(before),name
 fences=lambda t:re.findall(r'^\s*dmb\s+(ish(?:ld)?)\s*$',t,re.M)
 assert fences(before)==fences(after),name
 rows.append(dict(file=name,stores=len(calls),b1_fences=len(fences(before)),input_sha256=file['input_sha256'],output_sha256=hashlib.sha256(after.encode()).hexdigest()))
report=dict(status='PASS',files=len(rows),reserved_non_sp_stores=sum(r['stores'] for r in rows),all_original_instructions_reconstructed=True,b1_fences_preserved=sum(r['b1_fences'] for r in rows),ordinary_writer_forms=len(forms),runtime_guest_stack_writer=manifest['runtime_guest_stack_writer'],host_writers_complete=False,pending_writer=manifest['pending_writer'],rows=rows)
dest.write_text(json.dumps(report,indent=2)+'\n');print('FINAL_CORPUS_WRITER_COVERAGE_PASS',report['files'],report['reserved_non_sp_stores'],'stores; host writer remains pending')
