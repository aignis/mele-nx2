"""WSL: guard full real corpus + compatible runtime; explicit ABI and mixed-object controls."""
import argparse,hashlib,json,shutil,subprocess,sys
from pathlib import Path
import cpu_abi,link_guard
p=argparse.ArgumentParser();p.add_argument('--stage',type=Path,required=True);p.add_argument('--mode',choices=['on','off'],required=True);p.add_argument('--historical',type=Path,required=True);p.add_argument('--resume-controls',action='store_true');a=p.parse_args()
root=Path(__file__).resolve().parents[1];stage=a.stage.resolve();mode=stage/'corpus-evaluation'/a.mode;out=mode/'link-ordered';out.mkdir(exist_ok=a.resume_controls)
objects=sorted((mode/'objects').glob('code_*.o'))+[mode/'objects/guest_modules_synth.o'];assert len(objects)==466
runtime=sorted((stage/'runtime-host').glob('*.o'));assert runtime
cpu_abi.require(objects+[stage/'runtime-host/guest_context.o',stage/'runtime-host/guest_context_asm.o'])
(out/'corpus.rsp').write_text('\n'.join(map(str,objects))+'\n')
commands=[]
def run(cmd,name,expect=0):
 cmd=list(map(str,cmd));commands.append(cmd);r=subprocess.run(cmd,cwd=out,stdout=subprocess.PIPE,stderr=subprocess.STDOUT);(out/(name+'.txt')).write_bytes(r.stdout)
 if r.returncode!=expect:raise RuntimeError((name,r.returncode,r.stdout.decode(errors='replace')[-3000:]))
 return r.stdout.decode(errors='replace')
cmd=['aarch64-linux-gnu-gcc','-static','-no-pie','-Wl,--no-gc-sections,-Map,'+str(out/'final.map'),'-o',str(out/'lift-host')]+list(map(str,runtime))+['-Wl,--start-group','-lgcc','-lgcc_eh','-lc','-Wl,--end-group','@'+str(out/'corpus.rsp')]
if not a.resume_controls:
 run(cmd,'plan-link');shutil.copyfile(out/'final.map',out/'plan.map')
snap=link_guard.snapshot(out/'plan.map',out/'corpus.rsp',out)
policy={'files':{k:v['sha256'] for k,v in snap['files'].items()},'members':snap['members'],'cpu_abi':cpu_abi.ABI_ID.decode()}
if not a.resume_controls:(out/'policy.json').write_text(json.dumps(policy,indent=2)+'\n')
guard=[sys.executable,root/'scripts/link_guard.py','--plan-map',out/'plan.map','--map',out/'final.map','--rsp',out/'corpus.rsp','--policy',out/'policy.json','--manifest',out/'linked-manifest.json','--elf',out/'lift-host','--']
if not a.resume_controls:run(guard+cmd,'guarded-link')
else:
 previous=json.loads((out/'linked-manifest.json').read_text());assert previous['status']=='PASS'
 assert previous['before']==snap==previous['after'],'linked inputs changed'
 assert previous['elf']['sha256']==hashlib.sha256((out/'lift-host').read_bytes()).hexdigest()
controls=[]
for name in ['historical-corpus','untagged-runtime','wrong-ABI-corpus']:
 d=out/name;d.mkdir(exist_ok=a.resume_controls);old=objects[12] if name!='untagged-runtime' else stage/'runtime-host/guest_context.o';bad=d/old.name
 if a.resume_controls and (out/(name+'-reject.txt')).exists():
  assert 'incompatible CPU ABI' in (out/(name+'-reject.txt')).read_text()
  controls.append({'case':name,'substitution_hash_explicitly_allowed':True,'ABI_rejected_before_link':True,'reused_completed_negative':True,'object_sha256':hashlib.sha256(bad.read_bytes()).hexdigest()});continue
 if name=='historical-corpus':shutil.copyfile(a.historical.resolve(),bad)
 else:
  shutil.copyfile(old,bad);run(['aarch64-linux-gnu-objcopy','--strip-debug','--remove-section=.me1.cpuabi',bad],name+'-strip')
  if name=='wrong-ABI-corpus':
   (d/'abi.txt').write_bytes(cpu_abi.ABI_ID.replace(b'ME1CPU2',b'ME1CPU1')+b'\0');run(['aarch64-linux-gnu-objcopy','--add-section','.me1.cpuabi='+str(d/'abi.txt'),bad],name+'-tag')
 # Project the known plan LOAD path to the explicitly replaced real object. No
 # mixed binary is linked: ABI is required to reject it before invoking gcc.
 (d/'plan.map').write_text((out/'plan.map').read_text().replace(str(old),str(bad)))
 (d/'corpus.rsp').write_text((out/'corpus.rsp').read_text().replace(str(old),str(bad)))
 negative=link_guard.snapshot(d/'plan.map',d/'corpus.rsp',out)
 (d/'policy.json').write_text(json.dumps({'files':{k:v['sha256'] for k,v in negative['files'].items()},'members':negative['members'],'cpu_abi':cpu_abi.ABI_ID.decode()},indent=2))
 badcmd=[x.replace(str(old),str(bad)).replace(str(out/'corpus.rsp'),str(d/'corpus.rsp')).replace(str(out/'final.map'),str(d/'final.map')).replace(str(out/'lift-host'),str(d/'lift-host')) for x in cmd]
 text=run([sys.executable,root/'scripts/link_guard.py','--plan-map',d/'plan.map','--map',d/'final.map','--rsp',d/'corpus.rsp','--policy',d/'policy.json','--manifest',d/'rejected-manifest.json','--elf',d/'lift-host','--']+badcmd,name+'-reject',1)
 assert 'incompatible CPU ABI' in text,text
 assert not (d/'rejected-manifest.json').exists()
 controls.append({'case':name,'substitution_hash_explicitly_allowed':True,'ABI_rejected_before_link':True,'object_sha256':hashlib.sha256(bad.read_bytes()).hexdigest()})
(out/'results.json').write_text(json.dumps({'status':'GUARDED_LINK_PASS_NOT_PROMOTED','corpus_objects':len(objects),'runtime_objects':len(runtime),'policy_explicit_cpu_abi':cpu_abi.ABI_ID.decode(),'controls':controls,'commands':commands},indent=2)+'\n');print('FULL_PC_LINK_GUARD_PASS',a.mode,len(objects),len(runtime))
