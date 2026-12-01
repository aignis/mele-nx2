"""T1560 (candidata de trabajo). Exact127 plus effective129 stat provider."""
from pathlib import Path
import hashlib,json,subprocess,shutil,os
R=Path('/home/icasula/e2-t1560-compose131');O=Path('/mnt/v/masseffect/me1-sw2/out/131-work-prepared')
B=O.parent/'127-jumptable-corpus-prepared';P=O.parent/'126-savedata-stat';T='131-work-ME1'
SW=R/'runtime/switch';BUILD=SW/('build-'+T);OLD=Path('/home/icasula/e2-t1516-compose127/runtime/switch/build-127-jumptable-corpus-ME1')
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
assert i['NRO']['sha256']==read(B/'receipt.json')['NRO']['sha256']
j=read(O.parent/'129-savedata-stat-prepared/identity-effective.json')
checks=dict(base_manifest=manifest(B),provider_manifest=manifest(P),effective129_manifest=manifest(O.parent/'129-savedata-stat-prepared'))
assert set(p['objects_switch_pie'])=={'lift_savedata.o','lift_savedata_psf.o','psf.o'}
assert p['host_sanitizers']=='PASS POSIX and __SWITCH__ paths'
# Bind delivered source to producer commit, independently of its receipt format.
for name in ['lift_savedata.c','lift_savedata.h','lift_savedata_psf.cpp','lift_savedata_psf.h','psf_upstream/psf.cpp']:
 expected=subprocess.check_output(['git','-C',str(R),'show','5a2acb3:tests/candidate1512/'+name])
 assert expected.decode('utf-8-sig').replace('\r\n','\n')==(P/'source'/name).read_text(encoding='utf-8-sig'),name
BUILD.mkdir(exist_ok=True)
assert not (SW/(T+'.nro')).exists() and not (BUILD/(T+'-nx2.elf')).exists(),'clean link required'
for n,h in i['runtime'].items():assert sha(OLD/n)==h;shutil.copy2(OLD/n,BUILD/n)
for n,h in p['objects_switch_pie'].items():
 assert j['runtime'][n]==h and sha(P/'objects'/n)==h
 shutil.copy2(P/'objects'/n,BUILD/n)
for path,h in i['corpus'].items():assert sha(path)==h,path
for path,h in i['effective_archives'].items():assert sha(path)==h,path
for path,v in i['configs'].items():assert sha(path)==v['sha256'],path
objects={x.name:sha(x) for x in BUILD.glob('*.o')}
assert len(objects)==66
changed={n:h for n,h in objects.items() if h!=i['runtime'][n]}
assert changed==j['changed_runtime']
assert objects['sw_libc_shims.o']==i['runtime']['sw_libc_shims.o']
assert objects['sw_gnm_driver.o']==i['runtime']['sw_gnm_driver.o']
for n in ('test-preset.json','corpus.rsp'):shutil.copy2(B/n,O/n)
shutil.copy2(OLD.parent/'127-jumptable-corpus-ME1.nacp',SW/(T+'.nacp'))
link=read(B/'link-command.json');cmd=[x.replace('127-jumptable-corpus-ME1',T) for x in link['command']]
cmd=[('SWITCH_CORPUS_RSP='+str(O/'corpus.rsp')) if x.startswith('SWITCH_CORPUS_RSP=') else x for x in cmd]
env=os.environ.copy();env.update(link['env']);dump('link-command.json',dict(command=cmd,env=link['env'],cwd=str(SW)))
with (O/'run-link.log').open('w') as f:subprocess.run(cmd,cwd=SW,env=env,stdout=f,stderr=subprocess.STDOUT,check=True)
assert objects=={x.name:sha(x) for x in BUILD.glob('*.o')}
for x in (SW/(T+'.nro'),BUILD/(T+'-nx2.elf'),BUILD/(T+'.map')):shutil.copy2(x,O/x.name)
with (O/'check_nro.log').open('w') as f:subprocess.run(['python3',str(R/'scripts/check_nro.py'),str(O/(T+'.nro')),str(O/(T+'-nx2.elf'))],stdout=f,stderr=subprocess.STDOUT,check=True)
(O/'binary').mkdir(exist_ok=True)
subprocess.run(['/opt/devkitpro/tools/bin/elf2nro',str(O/(T+'-nx2.elf')),str(O/'binary/converted.nro'),'--nacp='+str(SW/(T+'.nacp'))],check=True)
assert sha(O/'binary/converted.nro')==sha(O/(T+'.nro'))
ident=dict(i);ident.update(task='T1560 (candidata de trabajo)',composition_commit=subprocess.check_output(['git','-C',str(R),'rev-parse','HEAD'],text=True).strip(),branch='e2/t1560-compose131',base_commit=i['composition_commit'],base_nro_sha256=i['NRO']['sha256'],runtime=objects,provider_commit='5a2acb39685c0313fc0c5c8deef839afc8d252ad',provider_receipt_sha256=sha(P/'receipt.json'),replaced_provider=p['objects_switch_pie'],changed_runtime=changed,checks=checks,status='LINK CHECK_NRO PASS; CONTROLS QEMU REVIEW ISA PENDING',review='PENDING',ISA='PENDING',FTP=False)
for key,n in (('NRO',T+'.nro'),('ELF',T+'-nx2.elf')):ident[key]=dict(name=n,bytes=(O/n).stat().st_size,sha256=sha(O/n))
ident['build_id']=(O/(T+'.nro')).read_bytes()[0x40:0x50].hex()
dump('identity-effective.json',ident);print('LINK CHECK_NRO ELF_TO_NRO PASS',ident['NRO'],flush=True)
