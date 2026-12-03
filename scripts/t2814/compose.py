"""Compose bridge-only Thor candidate; parity and semaphore objects excluded."""
from pathlib import Path
import subprocess,json,hashlib,shutil
R=Path('/mnt/v/masseffect/me1-sw2');O=R/'out/t2814';base=R/'out/t2737/off';sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
read=lambda p:json.loads(Path(p).read_text());save=lambda p,x:Path(p).write_text(json.dumps(x,indent=2)+'\n')
prior=read(base/'receipt.json')
old=next(p for p in prior['selected'] if p.endswith('/sw_libc_shims.o'))
assert sha(next(Path(p) for p in prior['selected'] if p.endswith('/sw_trampoline.o')))=='a979fded41aba797c86e605e19c0628334d6416551e43236a7500b63c8d42641'
assert sha(next(Path(p) for p in prior['selected'] if p.endswith('/sw_libm_shims.o')))=='980ae3d81a810b0795f27aedccee3781e6d3bc42be074ddc408c2176b58993c0'
for mode in ['control']:
 d=O/mode;d.mkdir(exist_ok=True)
 if mode=='off':
  for n in ['thor-manifest.json','symbols.json','probe-proof.json']:shutil.copyfile(base/n,d/n)
  manifest=read(d/'thor-manifest.json');manifest['binary']['path']=str(base/'thor.elf');manifest['task']='T2814';save(d/'thor-manifest.json',manifest);save(d/'receipt.json',dict(prior,task='T2814',mode=mode));continue
 obj=str(O/'corrected-shim.o');cmd=[obj if x==old else x.replace(str(base),str(d)) for x in prior['command']]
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
 manifest.update(task='T2814',binary=dict(path=str(d/'thor.elf'),sha256=sha(d/'thor.elf'),bytes=(d/'thor.elf').stat().st_size),link_command=cmd,retained_inputs=[dict(path=p,sha256=h) for p,h in selected.items()])
 save(d/'thor-manifest.json',manifest);save(d/'symbols.json',{k:syms[k] for k in ['g_threads','vo_flips']});save(d/'probe-proof.json',proof);save(d/'receipt.json',dict(task='T2814',mode=mode,selected=selected,changes={old:obj},command=cmd,sha256=sha(d/'thor.elf')))
print('PASS_CORRECTED_CONTROL_ORIGINAL_BRIDGE')

for symbol,target,forbidden in [('hle_dispatch_body','me1_math_dispatch_op','me1_math_dispatch_frame'),('hle_resolve_route','me1_math_resolve',None)]:
 text=subprocess.check_output(['aarch64-linux-gnu-objdump','-d','--disassemble='+symbol,str(O/'control/thor.elf')],text=True)
 (O/(symbol+'.disasm')).write_text(text);assert '<'+target+'>' in text,(symbol,target)
 if forbidden:assert '<'+forbidden+'>' not in text
save(O/'elf-gates.json',dict(status='PASS',original_bridge=True,math_retained=True,unique_inputs=len(selected),changes={old:obj},binary_sha256=sha(O/'control/thor.elf')))
