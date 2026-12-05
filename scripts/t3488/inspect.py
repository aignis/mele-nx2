"""Compare autonomous-delivery paths using retained objects, receipts and symbols only."""
import hashlib,json,re,subprocess
from pathlib import Path
R=Path('V:/masseffect/me1-sw2');O=R/'out/t3488';O.mkdir(exist_ok=True)
def load(p):return json.loads(Path(p).read_text(encoding='utf-8-sig'))
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def ref(p):return dict(path=str(p),sha256=sha(p))
def local(p):return Path(p.replace('/mnt/v/','V:/'))
def save(n,x):(O/n).write_text(json.dumps(x,indent=2))
def gitblob(commit,path):return subprocess.check_output(['git','show',commit+':'+path])
def tool(name,*args):
 c=['wsl','-d','Ubuntu','--','/opt/devkitpro/devkitA64/bin/aarch64-none-elf-'+name,*args]
 p=subprocess.run(c,stdout=subprocess.PIPE,stderr=subprocess.PIPE);assert p.returncode==0,p.stderr.decode(errors='replace');return p.stdout.decode(errors='replace')
control=load(R/'out/t3264/link-selection.json');candidate=load(R/'out/t3439/link-selection.json')
def flat(x):return {Path(p).name:dict(path=p,sha256=h,group=g)for g,rows in x['selected'].items()for p,h in rows.items()}
c,b=flat(control),flat(candidate)
critical=['runtime_lift.o','lift_overlay.o','lift_session.o','lift_autobench.o','lift_off_bench.o','lift_capture_exit.o','lift_capture_context.o','r0v3_capture.o']
comparison=[];receipts=[];calls=[]
pattern=re.compile(r'lift_(?:off_bench\w*|bench_\w*|capture_exit\w*|capture_sequence\w*|capture_io_\w*)')
for name in critical:
 a=c.get(name);z=b.get(name)
 for x in [a,z]:
  if x:assert sha(local(x['path']))==x['sha256']
 comparison.append(dict(member=name,control=a,candidate=z,identical=bool(a and z and a['sha256']==z['sha256'])))
 if name in ['runtime_lift.o','lift_overlay.o','lift_session.o','lift_autobench.o','lift_off_bench.o']:
  rp=R/'out/t3264'/(name+'.receipt.json');receipt=load(rp);assert receipt['object']['sha256']==a['sha256']
  sources=[]
  for src in receipt['sources']:
   data=gitblob(src['commit'],src['git_path']);assert hashlib.sha256(data).hexdigest()==src['sha256_before']==src['sha256_after']==src['git_blob_sha256']
   dest=O/(name+'.source.c');dest.write_bytes(data)
   sources.append(dict(commit=src['commit'],git_path=src['git_path'],blob_sha256=src['git_blob_sha256'],saved=ref(dest)))
   calls += [dict(object=name,source=src['git_path'],line=i+1,text=l)for i,l in enumerate(data.decode().splitlines())if pattern.search(l)or any(s in l for s in ['100000','ui->open','autobench_append','autobench_revision'])]
  receipts.append(dict(object=name,receipt=ref(rp),source_to_object='COMPILE_WRAPPER_MATCHED_OBJECT_AND_GIT_BLOBS',sources=sources))
  for label,obj in [('control',a),('candidate',z)]:
   if not obj:continue
   text=tool('objdump','-dr',obj['path']);lines=text.splitlines();matches=[]
   for i,l in enumerate(lines):
    if pattern.search(l):matches+=lines[max(0,i-2):i+1]
   (O/(label+'-'+name+'-calls.txt')).write_text('\n'.join(matches)+'\n')
backend_callbacks=[]
for label,receipt_path,object_path in [('control','out/t3179/backend.cpp.o.receipt.json','out/t3179/backend.cpp.o'),('candidate','out/t3376/1-backend.cpp.o.receipt.json','out/t3376/1-backend.cpp.o')]:
 rp=R/receipt_path;rr=load(rp);assert sha(R/object_path)==rr['object']['sha256']
 excerpts=[]
 for src in rr['sources']+rr['headers']:
  if src.get('git_path') not in ['renderer/base133/layers/01/backend.cpp','renderer/base133/layers/01/t8_fps_hud.h']:continue
  data=gitblob(src['commit'],src['git_path']);assert hashlib.sha256(data).hexdigest()==src['git_blob_sha256']==src['sha256_before']==src['sha256_after']
  excerpts.append(dict(path=src['git_path'],commit=src['commit'],sha256=src['git_blob_sha256'],calls=[dict(line=i+1,text=l)for i,l in enumerate(data.decode().splitlines())if any(t in l for t in ['lift_overlay','lift_capture_exit','lift_off_bench'])]))
 backend_callbacks.append(dict(label=label,receipt=ref(rp),object=ref(R/object_path),sources=excerpts))
symbols={}
for task in ['t3264','t3439']:
 elf=R/'out'/task/'switch-nx2.elf';table=tool('nm','--defined-only',str(elf).replace('\\','/').replace('V:/','/mnt/v/'))
 relevant=[l for l in table.splitlines()if pattern.search(l)];(O/(task+'-symbols.txt')).write_text('\n'.join(relevant)+'\n')
 symbols[task]=dict(elf=ref(elf),matching_defined_symbols=relevant)
assert not symbols['t3439']['matching_defined_symbols'],'Unexpected autonomous symbols: inspect rather than report missing'
# Link the known final ELF to the retained delivery/ISA identities, without rerunning either gate.
assert symbols['t3439']['elf']['sha256']==load(R/'out/t3443/receipt.json')['elf_sha256']
control_delivery=load(R/'out/t3264/delivery.json')
physical=load(R/'out/t3433/analysis.json')['T3264'];assert physical['identity_verified'] and physical['nro_sha256'].startswith('92df1599')
run=Path(physical['run']);off=run/'off-autobench.jsonl';events=[json.loads(l)for l in off.read_text().splitlines()if l.strip()];assert any(x.get('event')=='DONE'and x['elapsed_ms']>=100000 for x in events)
assert physical['run_end']
save('receipt.json',dict(task='T3488',status='MISSING_AUTONOMOUS_ROUTES_IN_EXACT_BLACKBOX',source_commit=subprocess.check_output(['git','rev-parse','HEAD'],text=True).strip(),generator=ref(Path(__file__)),identities=dict(control=ref(R/'out/t3264/T3264-OFF-ME1.nro'),candidate=ref(R/'out/t3439/T3439-N3.3-BLACKBOX-ME1.nro')),selections=dict(control=ref(R/'out/t3264/link-selection.json'),candidate=ref(R/'out/t3439/link-selection.json')),comparison=comparison,control_sources=receipts,control_call_sites=calls,backend_callbacks=backend_callbacks,linked_symbols=symbols,physical_control=dict(collection=ref(R/'out/t3432/receipt.json'),analysis=ref(R/'out/t3433/analysis.json'),off_autobench=ref(off),events=events,complete_field_present=any('complete' in x for x in events),run_end=physical['run_end'],run_directory=str(run)),missing=['Blackbox selection omits lift_autobench.o, lift_off_bench.o, lift_capture_exit.o, lift_capture_context.o and r0v3_capture.o used by T3264.','Blackbox runtime_lift.o, lift_overlay.o and lift_session.o differ from the control; no inheritance of control autonomous call paths.','Blackbox final ELF has no defined off_bench/bench/capture_exit/capture_sequence/capture_io symbols in the inspected families.','100-second autonomous measurement, menu-closed progress, off-autobench persistence and automatic closure cannot be transferred from T3264 to exact Blackbox 8f68c2ed.'],limits=['Static comparison only: no tests, QEMU, compilation, NRO modification or FTP.','T3264 physical DONE >=100 seconds and RUN_END do not establish Blackbox behavior.','No independent verification of menu-closed visual legibility is claimed from logs alone.','No graphical review, general bank, T3486 dependency or proposed repair included.']))
print('T3488 receipt assembled: autonomous paths missing in candidate; original control sources and call sites preserved')
