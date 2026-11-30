"""T1530 (gating efectivo): clean final link from validated composition contract."""
from pathlib import Path
import hashlib,json,subprocess,shutil,os
R=Path('/home/icasula/e2-t1530-compose128-fixed');O=Path('/mnt/v/masseffect/me1-sw2/out/128-normandy-profile-fixed');B=O.parent/'126-jumptable-savedata-prepared';T='128-normandy-profile-fixed-ME1';SW=R/'runtime/switch';BUILD=SW/('build-'+T)
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def read(p):return json.loads(Path(p).read_text())
def dump(n,v):(O/n).write_text(json.dumps(v,indent=2)+'\n')
i=read(B/'identity-effective.json');p=read(O/'preparation.json');link=read(O/'link-command.json')
assert p['texture_status']=='BOUND; FINAL LINK RESERVED' and not p['NRO_built']
assert p['base_nro']==i['NRO'] and p['base_nro']['sha256']=='4f1335ba0b8b05d2e8317d4277d25360e8166c20af6ec6164199423d470a8180'
assert p['corpus']==i['corpus'] and p['configs']==i['configs']
assert not (SW/(T+'.nro')).exists() and not (BUILD/(T+'-nx2.elf')).exists(),'clean link required'
assert set(n for n,h in p['runtime'].items() if h!=i['runtime'][n])=={'lift_threads.o','lift_dispatch.o','lift_overlay.o','lift_perf.o'}
for n,h in p['runtime'].items():assert sha(BUILD/n)==h,n
for path,h in p['corpus'].items():assert sha(path)==h,path
for path,h in p['effective_archives'].items():assert sha(path)==h,path
for path,v in p['configs'].items():assert sha(path)==v['sha256'],path
shutil.copy2('/home/icasula/e2-t1497-compose126/runtime/switch/126-jumptable-savedata-ME1.nacp',SW/(T+'.nacp'))
env=os.environ.copy();env.update(link['env'])
with (O/'run-link.log').open('w') as f:subprocess.run(link['command'],cwd=link['cwd'],env=env,stdout=f,stderr=subprocess.STDOUT,check=True)
assert {n:sha(BUILD/n) for n in p['runtime']}==p['runtime']
for x in (SW/(T+'.nro'),BUILD/(T+'-nx2.elf'),BUILD/(T+'.map')):shutil.copy2(x,O/x.name)
with (O/'check_nro.log').open('w') as f:subprocess.run(['python3',str(R/'scripts/check_nro.py'),str(O/(T+'.nro')),str(O/(T+'-nx2.elf'))],stdout=f,stderr=subprocess.STDOUT,check=True)
(O/'binary').mkdir(exist_ok=True)
subprocess.run(['/opt/devkitpro/tools/bin/elf2nro',str(O/(T+'-nx2.elf')),str(O/'binary/converted.nro'),'--nacp='+str(SW/(T+'.nacp'))],check=True)
assert sha(O/'binary/converted.nro')==sha(O/(T+'.nro'))
ident=dict(i);ident.update(task='T1530 (gating efectivo)',composition_commit=subprocess.check_output(['git','-C',str(R),'rev-parse','HEAD'],text=True).strip(),branch='e2/t1530-compose128-fixed',base_commit=i['composition_commit'],base_nro_sha256=i['NRO']['sha256'],runtime=p['runtime'],effective_archives=p['effective_archives'],runtime_commit='06a3fc77c8aec6744d90c524189c5970e53bfa0d',texture_commit='a8f4999',texture_binding_sha256=p['texture_binding_sha256'],status='LINK CHECK_NRO ELF_TO_NRO PASS; CONTROLS DICTIONARY REVIEW ISA PENDING',review='PENDING',ISA='PENDING',FTP=False)
for key,n in (('NRO',T+'.nro'),('ELF',T+'-nx2.elf')):ident[key]=dict(name=n,bytes=(O/n).stat().st_size,sha256=sha(O/n))
ident['build_id']=(O/(T+'.nro')).read_bytes()[0x40:0x50].hex();dump('identity-effective.json',ident)
print('LINK CHECK_NRO ELF_TO_NRO PASS',ident['NRO'],flush=True)
