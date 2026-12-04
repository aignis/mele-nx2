"""Final-ELF symbol/weak/assembly-root checks bound to candidate hashes."""
from pathlib import Path
import hashlib,json,subprocess,re
R=Path('/mnt/v/masseffect/me1-sw2');O=R/'out/t2856';sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
def symbols(path):
 out={}
 for line in subprocess.check_output(['aarch64-linux-gnu-readelf','-Ws',str(path)],text=True).splitlines():
  p=line.split()
  if len(p)==8 and p[0].endswith(':') and p[4] in ['GLOBAL','WEAK']:out[p[7]]={'type':p[3],'bind':p[4],'visibility':p[5],'defined':p[6]!='UND'}
 return out
r=dict(task='T2856',status='PENDING',platforms={})
try:
 for platform,receipt,base in [('thor',R/'out/t2850/thor/receipt.json',R/'out/t2592-thor-01/thor.elf'),('switch',R/'out/t2850/switch/lto-receipt.json',R/'out/t2643/switch.elf')]:
  j=json.loads(receipt.read_text());exe=Path(j['binary']);assert sha(exe)==j['binary_sha256'];old=symbols(base);new=symbols(exe);roots=j['roots'];assert all(s in new and new[s]['defined'] and old[s]==new[s] for s in roots)
  originals=([json.loads(Path(x['original_receipt']).read_text())['object']['path'] for x in json.loads((R/'out/t2850/normal-reconstruction.json').read_text())['rows']] if platform=='thor' else [x['original'] for x in j['objects']])
  publics={};weak=set()
  for obj in originals:
   for name,info in symbols(obj).items():
    if info['defined']:publics[name]=info
    if info['bind']=='WEAK':weak.add(name)
  weak_result={name:dict(base=old.get(name),candidate=new.get(name)) for name in sorted(weak)}
  assert all(x['base']==x['candidate'] for x in weak_result.values()),'Weak symbol resolution changed'
  selected=j.get('inherited_selected',j.get('selected'))
  asm=[p for p in selected if Path(p).name in ['sw_trampoline.o','guest_context_asm.o','lift_dispatch_support.o','sw_threads_asm.o','bare_guest_call.o','guest_call.o']]
  refs={}
  for obj in asm:
   assert sha(obj)==selected[obj]
   undefined={name for name,info in symbols(obj).items() if not info['defined']};needed=sorted(undefined & publics.keys());refs[obj]=needed
   assert all(name in new and new[name]['defined'] and new[name]==old[name] for name in needed),obj
  r['platforms'][platform]=dict(binary=str(exe),binary_sha256=sha(exe),base_binary_sha256=sha(base),roots=len(roots),weak=weak_result,assembly_dependencies=refs,scope='Symbol type/binding/visibility/definition; code/data sizes may change under LTO. Does not replace dynamic callback or register ABI tests.')
 r['status']='PASS_FINAL_SYMBOL_ABI_WEAK_ASSEMBLY_ROOTS'
except Exception as exc:r.update(status='FAIL_ABI',error=str(exc))
(O/'abi.json').write_text(json.dumps(r,indent=2)+'\n');print(r['status'],r.get('error',''),flush=True)
