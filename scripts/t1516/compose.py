"""T1516 (recuperacion del corpus). Exact126 plus one CPU object."""
from pathlib import Path
import hashlib,json,subprocess,shutil,os
R=Path('/home/icasula/e2-t1516-compose127');O=Path('/mnt/v/masseffect/me1-sw2/out/127-jumptable-corpus-prepared')
B=O.parent/'126-jumptable-savedata-prepared';P=O.parent/'127-cpu-jumptables';T='127-jumptable-corpus-ME1'
SW=R/'runtime/switch';BUILD=SW/('build-'+T);OLD=Path('/home/icasula/e2-t1497-compose126/runtime/switch/build-126-jumptable-savedata-ME1')
def sha(p):
 h=hashlib.sha256()
 with Path(p).open('rb') as f:
  for b in iter(lambda:f.read(4*1024*1024),b''):h.update(b)
 return h.hexdigest()
def read(p):return json.loads(Path(p).read_text())
def dump(n,v):(O/n).write_text(json.dumps(v,indent=2)+'\n')
def manifest(p):
 n=0
 for line in (p/'SHA256SUMS').read_text().splitlines():
  h,name=line.split(None,1);assert sha(p/name.lstrip('*'))==h,name;n+=1
 return n
subprocess.run(['git','-C',str(R),'merge-base','--is-ancestor','c85e557982eb054a9f2d5fc1c0d09c4a87817ada','HEAD'],check=True)
i=read(B/'identity-effective.json');p=read(P/'receipt.json')
assert i['NRO']['sha256']=='4f1335ba0b8b05d2e8317d4277d25360e8166c20af6ec6164199423d470a8180'
checks=dict(base_manifest=manifest(B),provider_manifest=manifest(P))
assert p['ready'] is True and p['commit']=='dbf62b5c2a9492767030f44247607f5a8c5bcb3a'
assert p['reference_nro']==i['NRO'] and p['reference_composition']==i['composition_commit']
assert p['reference_identity_sha256']==sha(B/'identity-effective.json')
assert p['runtime_changed'] is False and p['global_dispatch_changed'] is False
assert p['qemu']['status']=='PASS' and p['qemu']['cases']==64 and not p['qemu']['failures']
assert len(p['replacements'])==1
rep=p['replacements'][0];assert rep['path']=='objects/code_008.o'
assert i['corpus'][rep['reference_path']]==rep['reference_sha256']
assert sha(P/rep['path'])==rep['sha256']
BUILD.mkdir(exist_ok=True)
assert not (SW/(T+'.nro')).exists() and not (BUILD/(T+'-nx2.elf')).exists(),'clean link required'
for n,h in i['runtime'].items():assert sha(OLD/n)==h;shutil.copy2(OLD/n,BUILD/n)
for path,h in i['corpus'].items():assert sha(path)==h,path
for path,h in i['effective_archives'].items():assert sha(path)==h,path
for path,v in i['configs'].items():assert sha(path)==v['sha256'],path
objects={x.name:sha(x) for x in BUILD.glob('*.o')}
assert len(objects)==66
changed={n:h for n,h in objects.items() if h!=i['runtime'][n]}
assert not changed
corpus=dict(i['corpus']);del corpus[rep['reference_path']];corpus[str(P/rep['path'])]=rep['sha256']
shutil.copy2(B/'test-preset.json',O/'test-preset.json')
(O/'corpus.rsp').write_text('\n'.join(str(P/rep['path']) if path==rep['reference_path'] else path for path in i['corpus'])+'\n')
shutil.copy2(OLD.parent/'126-jumptable-savedata-ME1.nacp',SW/(T+'.nacp'))
link=read(B/'link-command.json');cmd=[x.replace('126-jumptable-savedata-ME1',T) for x in link['command']]
cmd=[('SWITCH_CORPUS_RSP='+str(O/'corpus.rsp')) if x.startswith('SWITCH_CORPUS_RSP=') else x for x in cmd]
link['env']['T1516_CORPUS_RECEIPT']=str(P/'receipt.json')
env=os.environ.copy();env.update(link['env']);dump('link-command.json',dict(command=cmd,env=link['env'],cwd=str(SW)))
with (O/'run-link.log').open('w') as f:subprocess.run(cmd,cwd=SW,env=env,stdout=f,stderr=subprocess.STDOUT,check=True)
assert objects=={x.name:sha(x) for x in BUILD.glob('*.o')}
for x in (SW/(T+'.nro'),BUILD/(T+'-nx2.elf'),BUILD/(T+'.map')):shutil.copy2(x,O/x.name)
with (O/'check_nro.log').open('w') as f:subprocess.run(['python3',str(R/'scripts/check_nro.py'),str(O/(T+'.nro')),str(O/(T+'-nx2.elf'))],stdout=f,stderr=subprocess.STDOUT,check=True)
(O/'binary').mkdir(exist_ok=True)
subprocess.run(['/opt/devkitpro/tools/bin/elf2nro',str(O/(T+'-nx2.elf')),str(O/'binary/converted.nro'),'--nacp='+str(SW/(T+'.nacp'))],check=True)
assert sha(O/'binary/converted.nro')==sha(O/(T+'.nro'))
ident=dict(i);ident.update(task='T1516 (recuperacion del corpus)',composition_commit=subprocess.check_output(['git','-C',str(R),'rev-parse','HEAD'],text=True).strip(),branch='e2/t1516-compose127',base_commit=i['composition_commit'],base_nro_sha256=i['NRO']['sha256'],runtime=objects,cpu_commit=p['commit'],cpu_receipt_sha256=sha(P/'receipt.json'),corpus=corpus,replaced_cpu=p['replacements'],qemu=p['qemu'],changed_runtime=changed,checks=checks,status='LINK CHECK_NRO PASS; CONTROLS QEMU REVIEW ISA PENDING',review='PENDING',ISA='PENDING',FTP=False)
for key,n in (('NRO',T+'.nro'),('ELF',T+'-nx2.elf')):ident[key]=dict(name=n,bytes=(O/n).stat().st_size,sha256=sha(O/n))
ident['build_id']=(O/(T+'.nro')).read_bytes()[0x40:0x50].hex()
dump('identity-effective.json',ident);print('LINK CHECK_NRO ELF_TO_NRO PASS',ident['NRO'],flush=True)
