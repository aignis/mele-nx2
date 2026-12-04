"""Prepare corrected helper bank and paired accepted ARM tree, preserving T2887."""
from pathlib import Path
import hashlib,json,subprocess,tarfile,io,shutil,re
from install import patch_context,patch_shifts
W=Path(__file__).resolve().parents[2];R=Path('V:/masseffect/me1-sw2');O=R/'out/t2894';O.mkdir(exist_ok=True)
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
old=json.loads((R/'out/t2873/execution.json').read_text())['inputs']
for n in ['tree.cpp','machine.h','recomp_context.h']:
 p=R/'out/t2873/generated'/n;assert sha(p)==old[n]
 shutil.copyfile(p,O/n)
(O/'recomp_context.h').write_text(patch_context((O/'recomp_context.h').read_text()),newline='\n')
for n in ['flags.h','flags-bank.cpp']:shutil.copyfile(W/'tests/t2894'/n,O/n)
# The instruction-step tree is byte-identical to T2873. Only helper inclusion changes.
assert sha(O/'tree.cpp')==old['tree.cpp']
prior=json.loads((R/'out/t2887/receipt.json').read_text())
for n in ['bridge.S','reference.S','fixture.inc']:
 p=R/'out/t2887'/n;shutil.copyfile(p,O/n)
 if n in prior['source_blobs']:assert sha(p)==prior['source_blobs'][n]
# Snapshot compare remains per field; optimize only equal-memory scanning/log volume.
bank=(W/'tests/t2887/bank.cpp').read_text()
bank=bank.replace('for(size_t i=0;i<0x2800000;i++)if(cm[i]!=rm[i])','if(memcmp(cm,rm,0x2800000))for(size_t i=0;i<0x2800000;i++)if(cm[i]!=rm[i])')
# Keep write-byte details only for case 0; every arena is still fully compared.
bank=bank.replace('static unsigned differences;','static unsigned differences;\nstatic unsigned current_case;')
start=bank.index(' printf("{\\"writes_at_checkpoint');end=bank.index(' if(count)',start)
bank=bank[:start]+' if(current_case==0){'+bank[start:end]+' }\n'+bank[end:]
bank=bank.replace(' #include "fixture.inc"',' current_case=cases;\n #include "fixture.inc"')
(O/'bank.cpp').write_text(bank,newline='\n')
# Build fixture through the same pinned D frontend and instruction-step lowerer.
pin='3aaddf5876ceebf51df19b8449948d7ec2847fca';M=O/'module';M.mkdir(exist_ok=True)
raw=subprocess.check_output(['git','archive',pin,'tests/t2548/historical'],cwd=W)
with tarfile.open(fileobj=io.BytesIO(raw)) as t:t.extractall(M,filter='data')
M=M/'tests/t2548/historical';C=M/'cmd/flagsgen';C.mkdir(parents=True,exist_ok=True)
s=(W/'tests/t2873/corpus.go').read_text().replace('func main(){','func corpusMain(){',1);(C/'main.go').write_text(s,newline='\n')
shutil.copyfile(W/'tests/t2894/shiftgen.go',C/'fixture_main.go');shutil.copyfile(W/'tests/t2873/corpus_test.go',C/'main_test.go')
for cmd in [['test','-mod=vendor','./cmd/flagsgen'],['run','-mod=vendor','./cmd/flagsgen',str(O/'shift-original.cpp')]]:
 p=subprocess.run(['C:/Program Files/Go/bin/go.exe',*cmd],cwd=M,capture_output=True,text=True);(O/('go-'+cmd[0]+'.log')).write_text(p.stdout+p.stderr);assert p.returncode==0,p.stderr
source=(O/'shift-original.cpp').read_text();patched=patch_shifts(source);assert patched.count('flags_shift_u')==12;assert 'set_flags_logic_' not in patched
(O/'shift-step.cpp').write_text(patched,newline='\n')
(O/'inputs.json').write_text(json.dumps(dict(parent_receipt_sha256=sha(R/'out/t2887/receipt.json'),original_cpp=old,historical_commit=pin,unchanged_tree_sha256=sha(O/'tree.cpp'),prepared={p.name:sha(p) for p in O.iterdir() if p.is_file()}),indent=2)+'\n')
print('prepared',O)
