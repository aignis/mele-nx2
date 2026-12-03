"""Compose independent semaphore-only Thor candidate; parity objects excluded."""
from pathlib import Path
import subprocess,json,hashlib,shutil
R=Path('/mnt/v/masseffect/me1-sw2');O=R/'out/t2747';base=R/'out/t2737/off';sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
read=lambda p:json.loads(Path(p).read_text());save=lambda p,x:Path(p).write_text(json.dumps(x,indent=2)+'\n')
prior=read(base/'receipt.json');native=read(O/'native-objects.json');gen=read(O/'bank/generation.json');assert gen['native_semaphore_body_equals_baseline']
for m in ['baseline','candidate']:
 rec=read(O/(m+'.native.receipt.json'));t=rec['transformations'][0]
 for e in [t['script']]+t['inputs']:assert e.get('git_blob_sha256',e['sha256_before'])==e['sha256_before']==e['sha256_after'],e['local_path']
# Full baseline instructions and relocations must exactly match accepted native object.
old=next(p for p in prior['selected'] if p.endswith('/lift_threads.o'))
asm=lambda p:subprocess.check_output(['aarch64-linux-gnu-objdump','-dr',str(p)],text=True).splitlines()[4:]
assert asm(old)==asm(O/'baseline-lift_threads.o'),'Fresh baseline drifted from selected native code'
save(O/'baseline-equivalence.json',dict(status='PASS_IDENTICAL_INSTRUCTIONS_AND_RELOCATIONS',accepted_object=old,accepted_sha256=sha(old),fresh_baseline_sha256=sha(O/'baseline-lift_threads.o'),historical_header_limits='Original receipt incomplete; fresh source/header provenance and full executable disassembly equality separately established'))
for mode in ['off','on']:
 d=O/mode;d.mkdir(exist_ok=True)
 if mode=='off':
  for n in ['thor.elf','thor.map','thor-manifest.json','symbols.json','probe-proof.json']:shutil.copyfile(base/n,d/n)
  manifest=read(d/'thor-manifest.json');manifest['binary']['path']=str(d/'thor.elf');manifest['task']='T2747';save(d/'thor-manifest.json',manifest);save(d/'receipt.json',dict(prior,task='T2747',mode=mode));continue
 obj=str(O/'candidate-lift_threads.o');cmd=[obj if x==old else x.replace(str(base),str(d)) for x in prior['command']]
 selected={obj if p==old else p:sha(obj) if p==old else h for p,h in prior['selected'].items()}
 assert all(sha(p)==h for p,h in prior['selected'].items())
 with (d/'link.log').open('w') as f:subprocess.run(cmd,check=True,stdout=f,stderr=subprocess.STDOUT)
 loads={x[5:].strip() for x in (d/'thor.map').read_text().splitlines() if x.startswith('LOAD ')};assert set(selected)<=loads and old not in loads
 # Entire guest corpus and all probes remain bit-identical; verify exact guest offsets in linked ELF.
 syms={x.split()[-1]:int(x.split()[0],16) for x in subprocess.check_output(['aarch64-linux-gnu-nm',str(d/'thor.elf')],text=True).splitlines() if len(x.split())==3}
 oldsyms={x.split()[-1]:int(x.split()[0],16) for x in subprocess.check_output(['aarch64-linux-gnu-nm',str(base/'thor.elf')],text=True).splitlines() if len(x.split())==3}
 import struct
 data=(d/'thor.elf').read_bytes();off=struct.unpack_from('<Q',data,32)[0];ent,n=struct.unpack_from('<HH',data,54)
 def word(v):
  for i in range(n):
   typ,flags,pos,va,pa,fs,ms,align=struct.unpack_from('<IIQQQQQQ',data,off+i*ent)
   if typ==1 and va<=v<va+fs:return struct.unpack_from('<I',data,pos+v-va)[0]
  raise AssertionError('unmapped')
 manifest=read(base/'thor-manifest.json');ordered=sorted((v,k) for k,v in oldsyms.items() if k in syms)
 def relocate(pc):
  val=int(pc,16);a,k=max((a,k) for a,k in ordered if a<=val);return hex(syms[k]+val-a)
 proof=[]
 for row in manifest['application_probes']+manifest['task_probes']+[manifest['ret_probe']]:
  original=row.get('host_pc');row['host_pc']=relocate(original);assert word(int(row['host_pc'],16))==int(row['original'],16);proof.append(dict(old=original,new=row['host_pc'],word=row['original']))
 manifest['ret_probe']['success_host_pc']=hex(syms[manifest['ret_probe']['success_symbol']])
 manifest.update(task='T2747',binary=dict(path=str(d/'thor.elf'),sha256=sha(d/'thor.elf'),bytes=(d/'thor.elf').stat().st_size),link_command=cmd,retained_inputs=[dict(path=p,sha256=h) for p,h in selected.items()])
 save(d/'thor-manifest.json',manifest);save(d/'symbols.json',{k:syms[k] for k in ['g_threads','vo_flips']});save(d/'probe-proof.json',proof);save(d/'receipt.json',dict(task='T2747',mode=mode,selected=selected,changes={old:obj},command=cmd,sha256=sha(d/'thor.elf')))
print('PASS_SEMAPHORE_ONLY_COMPOSE_NO_PARITY')
