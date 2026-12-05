"""T3454: retained T2130/T2133 hosrun recipe, exact NRO inputs, bounded pair.
QEMU executes the AArch64 Linux loader, which maps and patches the supplied NRO.
No Linux game ELF substitution, service bypass, Vulkan rerun or Horizon claim.
"""
from pathlib import Path
import hashlib,json,subprocess,os,time,signal,re,shutil
R=Path('/mnt/v/masseffect/me1-sw2');O=R/'out/t3454';O.mkdir(exist_ok=True)
def sha(p):
 h=hashlib.sha256()
 with Path(p).open('rb') as f:
  for b in iter(lambda:f.read(1024*1024),b''):h.update(b)
 return h.hexdigest()
def load(p):return json.loads(Path(p).read_text())
loader=R/'out/t2130-qemu/loader/src/hosrun';qemu=Path('/usr/bin/qemu-aarch64-static');assert loader.is_file() and qemu.is_file()
prior=load(R/'out/t2130-qemu/receipt.json');isa=load(R/'out/t3443/receipt.json');delivery=load(R/'out/t3439/delivery.json')
selection=R/'out/t3439/link-selection.json';assert sha(selection)==isa['selection_sha256'];assert sha(R/'out/t3439/switch.map')==isa['map_sha256']
selected=load(selection)['selected']['switch'];input_rows=[]
for p,h in selected.items():assert sha(p)==h,p;input_rows.append(dict(path=p,sha256=h))
base=load(R/'out/t2643/receipt.json');bn=next(R/'out/t2643'/n for n in base['artifacts'] if n.endswith('.nro'))
nro=R/'out/t3439/T3439-N3.3-BLACKBOX-ME1.nro';assert sha(nro)==isa['nro_sha256']=='8f68c2ed136abfc12a1d8c141966278418688b93d48794348d3caf6e1768e712';assert sha(bn)==base['artifacts'][bn.name]['sha256']
report=dict(task='T3454',status='RUNNING',candidate_nro_sha256=sha(nro),selection_sha256=sha(selection),selected_inputs=input_rows,loader=dict(path=str(loader),sha256=sha(loader),historical_sha256=prior['runner']['sha256']),qemu=dict(path=str(qemu),sha256=sha(qemu),version=subprocess.check_output([qemu,'--version'],text=True).splitlines()[0]),reused_evidence={str(p.relative_to(R)):sha(p) for p in [R/'out/t3443/receipt.json',R/'out/t3439/isolation.json',R/'out/t3439/delivery.json']},runs=[])
(O/'receipt.json').write_text(json.dumps(report,indent=2)+'\n')
for label,n in [('candidate',nro),('control',bn)]:
 d=O/label;d.mkdir(exist_ok=True);sd=d/'sdmc';sd.mkdir(exist_ok=True);cmd=[str(qemu),'-L','/usr/aarch64-linux-gnu',str(loader),'--sdmc',str(sd),str(n)];env=dict(os.environ,HOS_LOG_LEVEL='trace');start=time.time();timedout=False
 with (d/'qemu.log').open('wb') as log:
  p=subprocess.Popen(cmd,cwd=d,env=env,stdout=log,stderr=subprocess.STDOUT,start_new_session=True)
  try:p.wait(timeout=55)
  except subprocess.TimeoutExpired:timedout=True;os.killpg(p.pid,signal.SIGKILL);p.wait()
 text=(d/'qemu.log').read_text(errors='replace');row=dict(label=label,command=cmd,cwd=str(d),environment_override={'HOS_LOG_LEVEL':'trace'},nro_sha256=sha(n),elapsed_s=time.time()-start,returncode=p.returncode,timeout=timedout,log_sha256=sha(d/'qemu.log'),milestones=[x for x in text.splitlines() if any(t in x for t in ['module','patches','main thread','fatal','unknown id','GetInfo','SIG','error','Error'])][-80:])
 report['runs'].append(row);(O/'receipt.json').write_text(json.dumps(report,indent=2)+'\n');print(label,'rc',p.returncode,'timeout',timedout,'tail',text[-1800:],flush=True)
assert sha(nro)==report['candidate_nro_sha256'];assert sha(loader)==report['loader']['sha256'];report['status']='OBSERVED_REQUIRES_PHASE_ANALYSIS';report['limits']=['QEMU executes Linux AArch64 hosrun; it loads supplied exact NRO and patches SVC/counter instructions in memory. Not native Horizon execution.','No claim that a host or rebuilt ELF is the NRO. Final object correspondence inherits hash-bound T3439 selection and T3443 linked-byte evidence, not a fresh review/ISA.','No service bypass, new instrumentation, Vulkan run, NRO modification or FTP.'];(O/'receipt.json').write_text(json.dumps(report,indent=2)+'\n')
