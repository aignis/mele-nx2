"""Compose T2994 on accepted T2971 inputs; private derived source changes log path only."""
from pathlib import Path
import hashlib,json,subprocess,os
R=Path('/mnt/v/masseffect/me1-sw2');O=R/'out/t2996';O.mkdir(exist_ok=True);F=Path('/home/icasula/e4-t2889-masseffect-nx');r=json.loads((R/'out/t2994/prepare-receipt.json').read_text());sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
assert r['fork_commit'] in subprocess.check_output(['git','-C',str(F),'ls-remote','origin','refs/heads/entrega/2994-profiler-marks'],text=True)
records=[];replace={}
for x in r['objects']:
 if x['variant']!='ON':continue
 rel=str(Path(x['source']).relative_to(F));blob=subprocess.check_output(['git','-C',str(F),'show',r['fork_commit']+':'+rel]);assert hashlib.sha256(blob).hexdigest()==x['source_sha256']==x['blob_sha256'];assert sha(x['object'])==x['object_sha256'];records.append(x.copy())
mark=next(x for x in records if x['source'].endswith('t2957_marks.c'));S=O/'source/tools/switch2';S.mkdir(parents=True,exist_ok=True)
blob=subprocess.check_output(['git','-C',str(F),'show',r['fork_commit']+':tools/switch2/t2957_marks.c']);assert blob.count(b'sdmc:/switch/t2957-probe.log')==1
src=S/'t2957_marks.c';src.write_bytes(blob.replace(b'sdmc:/switch/t2957-probe.log',b'sdmc:/switch/t2994-profiler.log'));obj=O/'t2994_marks.o';cmd=mark['command'].copy();cmd[cmd.index('-o')+1]=str(obj);cmd[cmd.index('-c')+1]=str(src);cmd[cmd.index('-MF')+1]=str(obj)+'.d';os.environ['DEVKITPRO']='/opt/devkitpro'
subprocess.run(cmd,cwd=r['link_cwd'],check=True);replace[mark['object']]=str(obj);mark.update(derived_source=str(src),derived_source_sha256=sha(src),transformation='one literal SD path replacement only',derived_object=str(obj),derived_object_sha256=sha(obj),derived_command=cmd)
for x in r['inherited']:assert sha(x['path'])==x['sha256']
link=[replace.get(x,x)for x in r['link_command']];link[link.index('-o')+1]=str(O/'t2994-composed.elf');link=[('-Wl,-Map,'+str(O/'t2994-composed.map'))if x.startswith('-Wl,-Map,')else x for x in link]
inputs=[]
for t in link[1:]:
 if t.endswith(('.a','.o')):
  p=Path(t);p=p if p.is_absolute()else Path(r['link_cwd'])/p;inputs.append(dict(path=str(p),sha256=sha(p),bytes=p.stat().st_size))
assert not (O/'t2994-composed.elf').exists()
with (O/'link.log').open('w')as f:subprocess.run(link,cwd=r['link_cwd'],check=True,stdout=f,stderr=subprocess.STDOUT)
for x in inputs:assert sha(x['path'])==x['sha256']
text=(O/'t2994-composed.map').read_text();assert 'libgcc.a(unwind-dw2.o)'not in text and str(obj)in text
for x in records:assert x.get('derived_object',x['object'])in text
receipt=dict(task='T2996',base_commit='d756acd9ad3ba0cab0877cafb0dec3c987e0f774',fork_commit=r['fork_commit'],objects=records,inputs=inputs,link_command=link,link_cwd=r['link_cwd'],elf_sha256=sha(O/'t2994-composed.elf'),map_sha256=sha(O/'t2994-composed.map'),sd_log='sdmc:/switch/t2994-profiler.log',provenance=r['provenance'])
(O/'link-receipt.json').write_text(json.dumps(receipt,indent=2)+'\n');print('PASS two ON replacements, distinct log, inherited hashes, link')
