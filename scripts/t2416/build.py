"""Compile the sealed single-object candidate with the existing provenance wrapper."""
from pathlib import Path
import hashlib,json,os,shutil,subprocess,sys
W=Path(__file__).resolve().parents[2];R=Path('/mnt/v/masseffect/me1-sw2');O=R/'out/t2416-io-counter-acquire';B=Path('/tmp/me1-build/t2416-object')
os.environ.update(GIT_DIR=str(R/'.git/worktrees/me1-sw2-da9869'),GIT_COMMON_DIR=str(R/'.git'),GIT_WORK_TREE=str(W))
sys.path.insert(0,str(W/'scripts/t1987'));from compile_with_receipt import compile_with_receipt
sys.path.insert(0,str(W/'scripts'));from cpu_abi import require
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
def save(p,x):p.write_text(json.dumps(x,indent=2)+'\n')
commit=subprocess.check_output(['git','rev-parse','HEAD'],cwd=W,text=True).strip()
remote=subprocess.check_output(['git','ls-remote','origin','refs/heads/entrega/t2416-io-counter-acquire'],cwd=W,text=True).split()[0];assert remote==commit
assert all(shutil.disk_usage(p).free>40*1024**3 for p in ['/mnt/c','/mnt/v','/tmp'])
B.mkdir(parents=True,exist_ok=True)
src=O/'code_139.s';obj=B/'code_139.o';receipt=O/'compile.json'
inputs=[]
for path in ['scripts/t2416/prepare.py','scripts/t2416/build.py']:
 p=W/path;blob=subprocess.check_output(['git','show',commit+':'+path],cwd=W);assert p.read_bytes()==blob,path
 inputs.append(dict(local_path=str(p),repo=str(W),commit=commit,git_path=path))
base=json.loads((R/'out/t2412-io-acquire/replacement-recipe.json').read_text());old=base['rows'][0]
for k in ['source','object','compile_receipt']:assert sha(old[k])==old[k+'_sha256']
f3base=json.loads((R/'out/t2328-af-variant/corpus-receipt.json').read_text());ref=next(x for x in f3base['rows'] if x['name']=='code_139.o')
for k in ['source','object','compile_receipt']:assert sha(ref[k])==ref[k+'_sha256']
for p in [Path(old['source']),Path(ref['source']),R/'out/wt-yield/out/lift/guest_image.bin']:inputs.append(dict(local_path=str(p)))
transform=dict(name='T2416-exact-existing-F3-TSO-lowering-14-readers',script=inputs[0],inputs=inputs[1:],outputs=[str(src)],command=['python3',str(W/'scripts/t2416/prepare.py')])
command=['/opt/devkitpro/devkitA64/bin/aarch64-none-elf-gcc','-c','-mcpu=cortex-a78c+crypto',str(src),'-o',str(obj)]
rec,rc,out,err=compile_with_receipt(object_path=str(obj),receipt_path=str(receipt),command=command,source_repo=str(W),source_commit=commit,generated_sources=[str(src)],transform_specs=[transform]);(O/'compile.log').write_text(out+err);assert rc==0,err[-2500:];require([obj])
dest=O/'code_139.o';shutil.copyfile(obj,dest)
delta=json.loads((O/'delta.json').read_text());assert delta['source']['sha256']==sha(src)
# No opcode change other than the exact F3 crossing/TSO access templates.
objdump='/opt/devkitpro/devkitA64/bin/aarch64-none-elf-objdump'
import re,collections
def ops(p):return collections.Counter(re.findall(r'^\s*[0-9a-f]+:\s+[0-9a-f]{8}\s+([a-z0-9.]+)',subprocess.check_output([objdump,'-d',str(p)],text=True),re.M))
diff=ops(dest);diff.subtract(ops(old['object']));diff={k:v for k,v in diff.items() if v}
assert ops(dest)['ldaddal']==ops(old['object'])['ldaddal'] and ops(dest)['swpal']==ops(old['object'])['swpal']
assert diff=={'add':26,'eor':13,'tbz':13,'b':13,'dmb':13,'ldapr':13},diff
# Carry forward existing local-order candidate, replacing only this previously unchanged object.
corpus=json.loads((R/'out/t2390-ring-objects/candidate-corpus.json').read_text());rows=corpus['rows'];assert len(rows)==466
prior=next(x for x in rows if x['name']=='code_139.o');assert prior['object_sha256']==old['replaces']['object_sha256']
row=dict(name='code_139.o',source=str(src),source_sha256=sha(src),object=str(dest),object_sha256=sha(dest),compile_receipt=str(receipt),compile_receipt_sha256=sha(receipt))
for x in rows:assert sha(x['object'])==x['object_sha256']
combined=[row if x['name']==row['name'] else x for x in rows]
(O/'corpus.rsp').write_text('\n'.join(x['object'] for x in combined)+'\n')
save(O/'replacement-recipe.json',dict(task='T2416',commit=commit,remote_hash=remote,status='LOCAL_CANDIDATE_NOT_4_2_ACCEPTANCE',rows=[dict(row,replaces=old,original_f4=prior)],pcs=[x['pc'] for x in delta['sites']],reference=ref,baseline_manifest_sha256=sha(R/'out/t2390-ring-objects/candidate-corpus.json'),delta_sha256=sha(O/'delta.json'),instruction_count_delta=diff,other_objects=465,bank=json.loads((O/'bank.json').read_text()),limits=['No changes to measured F4 or E1 ring witnesses','No Thor or SD run','F3 crossing behavior restored exactly, not a new global TSO policy','Inherited source-to-object gaps unchanged; final composition ISA/ELF/NRO binding pending']))
save(O/'candidate-corpus.json',dict(task='T2416',rows=combined,inherited=465,replaced=1))
save(O/'verification.json',dict(task='T2416',status='PASS_SINGLE_OBJECT_DELTA_AND_DIRECTED_BANK',commit=commit,remote_hash=remote,source= row['source_sha256'],object=row['object_sha256'],sites=14,instruction_count_delta=diff,compile_receipt_sha256=sha(receipt),replacement_recipe_sha256=sha(O/'replacement-recipe.json'),bank_sha256=sha(O/'bank.json'),space_free={p:shutil.disk_usage(p).free for p in ['/mnt/c','/mnt/v','/']}))
print('PASS one compiled object; 14 restored F3 acquires; 465 corpus objects preserved')
