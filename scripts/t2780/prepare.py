"""Prepare only: validate T2747 semaphore object against clean T2769 inputs.
No link execution is implemented. The emitted command requires Thor acceptance
and explicit authorization before use; rerun this validator immediately before it.
"""
from pathlib import Path
import hashlib, json, subprocess, shlex, re
W=Path(__file__).resolve().parents[2]
R=Path('/mnt/v/masseffect/me1-sw2'); O=R/'out/t2780'; O.mkdir(exist_ok=True)
G=['git','--git-dir='+str(R/'.git/worktrees/t2432-collector'),'--work-tree='+str(W)]
def git(*args): return subprocess.check_output(G+list(args))
def sha(p): return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def read(p): return json.loads(Path(p).read_text())
def save(p,d): Path(p).write_text(json.dumps(d,indent=2)+'\n')
BASE='1322890a6d28708e1c55879b2825b3227c39711c'
CAND='f75789d66a81a26127dbfeac9043ed2bf1768d1a'
SRC='runtime/switch/source/lift_threads.c'
subprocess.run(['python3',str(W/'scripts/t2769/prepare.py')],check=True)
b=read(R/'out/t2769/receipt.json'); selected=b['selected'].copy()
assert len(selected)==538
old=next(p for p in selected if p.endswith('/lift_threads.o'))
manifest=R/'out/t2747/switch/switch-objects.json'
assert sha(manifest)=='62432c9496ddba9546ad5bef88b0e71555506e2b0a8850ed49b8817d7f182f5b'
m=read(manifest); rows={r['label']:r for r in m['objects']}
for label,row in rows.items():
 assert sha(row['object'])==row['sha256']
 assert sha(row['receipt'])==row['receipt_sha256']
 rec=read(row['receipt']); assert rec['compile_returncode']==0 and not rec['transformations']
 assert rec['object']['sha256']==row['sha256']
 for e in rec['sources']+rec['headers']:
  assert e['origin']=='git',e
  raw=git('show',e['commit']+':'+e['git_path'])
  assert hashlib.sha256(raw).hexdigest()==e['git_blob_sha256']==e['sha256_before']==e['sha256_after']==sha(e['local_path']),e['git_path']
  # All compiled inputs are accepted base bytes except the one semaphore source.
  expected=git('show',(CAND if label=='candidate' and e['git_path']==SRC else BASE)+':'+e['git_path'])
  assert raw==expected,e['git_path']
 assert len(rec['sources'])==1 and rec['sources'][0]['git_path']==SRC
candidate=rows['candidate']['object']
# Exact semaphore source delta, kept separate from active runtime and diagnostics.
patch=git('diff',BASE,CAND,'--',SRC)
assert patch
(O/'semaphore-only.patch').write_bytes(patch)
# Fresh OFF must match the retained accepted Switch machine code and relocations.
objdump='/opt/devkitpro/devkitA64/bin/aarch64-none-elf-objdump'
def asm(p): return subprocess.check_output([objdump,'-dr',p]).splitlines()[4:]
assert asm(old)==asm(rows['baseline']['object']),'Switch baseline executable drift'
selected.pop(old); selected[candidate]=rows['candidate']['sha256']
assert len(selected)==538
for p,h in selected.items(): assert sha(p)==h,p
for p in selected:
 assert not any(t in p for t in ['/t2734/','/t2736/','/t2745/','/t2760/','/t2763/','/t2766/','lift_calibration']),p
 assert Path(p).name != 'capture.o',p
# Inspect all defined and undefined symbols, including archive members.
nm='/opt/devkitpro/devkitA64/bin/aarch64-none-elf-nm'
forbidden=re.compile(r'lift_calibration_|r0v3_|t2736',re.I)
hits=[]
for p in selected:
 scan=subprocess.run([nm,p],capture_output=True,text=True)
 assert scan.returncode==0,(p,scan.stderr)
 hits.extend((p,line) for line in scan.stdout.splitlines() if forbidden.search(line))
assert not hits,hits
cmd=[candidate if x==old else x for x in b['command']]
assert cmd.count(candidate)==1 and old not in cmd
cmd[cmd.index('-o')+1]=str(O/'semaphore.elf')
cmd=[('-Wl,-Map,'+str(O/'semaphore.map') if x.startswith('-Wl,-Map,') else x) for x in cmd]
assert set(selected)<=set(cmd)
(O/'link-command.txt').write_text(shlex.join(cmd)+'\n')
rec=dict(task='T2780',status='RECIPE_READY_NO_LINK_NOT_ACCEPTED',base_recipe='out/t2769/receipt.json',base_recipe_sha256=sha(R/'out/t2769/receipt.json'),accepted_source=BASE,candidate_source=CAND,source_delta='out/t2780/semaphore-only.patch',source_delta_sha256=sha(O/'semaphore-only.patch'),total_inputs=538,retained_by_hash_without_new_provenance=537,replacements=[dict(old=old,old_sha256=b['selected'][old],new=candidate,new_sha256=sha(candidate),compile_receipt=rows['candidate']['receipt'],compile_receipt_sha256=rows['candidate']['receipt_sha256'])],selected=selected,command=cmd,switch_baseline_instructions_relocations_equal=True,compiled_sources_and_headers_match_declared_git_blobs=True,compiled_inputs_equal_accepted_except_semaphore_source=True,excluded_diagnostic_sources=b['inactive_extra_sources_preserved'],diagnostic_symbol_patterns=forbidden.pattern,diagnostic_symbol_hits=hits,symbol_inputs_checked=len(selected),link_executed=False,optimization_accepted=False,thor_gate='Pending; no link/NRO/delivery until Thor gain and explicit authorization',scope='Preparation only; no new tests/compilation/ISA/NRO/FTP. Historical inputs conserved by hash, not globally source-object accredited.')
env_path=R/'out/t2438-f4-switch/link-command.json'
rec['link_environment'] = read(env_path)['env']
rec['link_environment_receipt_sha256'] = sha(env_path)
save(O/'receipt.json',rec)
print(rec['status'],'selected',len(selected),'retained',537,'diagnostic_hits',len(hits))


