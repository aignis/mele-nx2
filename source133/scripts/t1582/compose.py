from pathlib import Path
import subprocess,shutil,json,hashlib,os
R=Path('/home/icasula/e2-t1582-compose133'); O=Path('/mnt/v/masseffect/me1-sw2/out/133-savedata-names-prepared'); B=O.parent/'131-work-prepared'; P=O.parent/'126-savedata-stat'; D=O.parent/'savedata-name-contract-fixed'; T='133-savedata-names-ME1'; SW=R/'runtime/switch'; BUILD=SW/('build-'+T); OLD=Path('/home/icasula/e2-t1560-compose131/runtime/switch/build-131-work-ME1')
def sha(p):
 h=hashlib.sha256()
 with Path(p).open('rb') as f:
  for x in iter(lambda:f.read(4194304),b''): h.update(x)
 return h.hexdigest()
def read(p):return json.loads(Path(p).read_text(encoding='utf-8-sig'))
def dump(n,v):(O/n).write_text(json.dumps(v,indent=2)+'\n')
O.mkdir(exist_ok=True); BUILD.mkdir(exist_ok=True); (O/'source').mkdir(exist_ok=True)
i=read(B/'identity-effective.json')
assert not (SW/(T+'.nro')).exists(),'clean link required'
for line in (B/'SHA256SUMS').read_text().splitlines():
 h,n=line.split(None,1); assert sha(B/n.lstrip('*'))==h,n
for n,h in i['runtime'].items():assert sha(OLD/n)==h; shutil.copy2(OLD/n,BUILD/n)
for path,h in i['corpus'].items():assert sha(path)==h,path
for path,h in i['effective_archives'].items():assert sha(path)==h,path
for path,v in i['configs'].items():assert sha(path)==v['sha256'],path
src=P/'source/lift_savedata.c'; assert sha(src)=='1eb87d878b79daea10b3c1a0e9a8d45200d410e4847b09e0b13e63f3e20e7c65'
shutil.copy2(P/'source/lift_savedata_psf.h',O/'source/lift_savedata_psf.h'); shutil.copy2(src,O/'source/lift_savedata.c'); shutil.copy2(P/'source/lift_savedata.h',O/'source/lift_savedata.h'); shutil.copy2(D/'provider-name-contract.patch',O/'source/provider-name-contract.patch')
for n in ('lift_savedata.c','provider-name-contract.patch'):
 p=O/'source'/n; p.write_text(p.read_text())
subprocess.run(['patch','--batch','-p1','-i',str(O/'source/provider-name-contract.patch')],cwd=O/'source',check=True)
assert (O/'source/lift_savedata.c').read_text()==(D/'lift_savedata.c').read_text()
cmd=read(P/'commands.json')[0]; cmd=[str(O/'source/lift_savedata.c') if x==str(src) else str(BUILD/'lift_savedata.o') if x==str(P/'objects/lift_savedata.o') else x for x in cmd]
dump('compile-command.json',cmd)
with (O/'compile.log').open('w') as f:subprocess.run(cmd,stdout=f,stderr=subprocess.STDOUT,check=True)
objects={p.name:sha(p) for p in BUILD.glob('*.o')}; changed={n:h for n,h in objects.items() if h!=i['runtime'][n]}; assert set(changed)=={'lift_savedata.o'} and len(objects)==66
for n in ('test-preset.json','corpus.rsp'):shutil.copy2(B/n,O/n)
shutil.copy2(OLD.parent/'131-work-ME1.nacp',SW/(T+'.nacp'))
link=read(B/'link-command.json'); cmd=[x.replace('131-work-ME1',T) for x in link['command']]; cmd=[('SWITCH_CORPUS_RSP='+str(O/'corpus.rsp')) if x.startswith('SWITCH_CORPUS_RSP=') else x for x in cmd]; env=os.environ.copy();env.update(link['env']);dump('link-command.json',dict(command=cmd,env=link['env'],cwd=str(SW)))
with (O/'run-link.log').open('w') as f:subprocess.run(cmd,cwd=SW,env=env,stdout=f,stderr=subprocess.STDOUT,check=True)
assert objects=={p.name:sha(p) for p in BUILD.glob('*.o')}
for p in (SW/(T+'.nro'),BUILD/(T+'-nx2.elf'),BUILD/(T+'.map'),SW/(T+'.elf')):shutil.copy2(p,O/p.name)
with (O/'check_nro.log').open('w') as f:subprocess.run(['python3',str(R/'scripts/check_nro.py'),str(O/(T+'.nro')),str(O/(T+'-nx2.elf'))],stdout=f,stderr=subprocess.STDOUT,check=True)
(O/'binary').mkdir(exist_ok=True);subprocess.run(['/opt/devkitpro/tools/bin/elf2nro',str(O/(T+'-nx2.elf')),str(O/'binary/converted.nro'),'--nacp='+str(SW/(T+'.nacp'))],check=True); assert sha(O/'binary/converted.nro')==sha(O/(T+'.nro'))
i.update(task='T1582 (contrato de nombres)',branch='e2/t1582-compose133',base_nro_sha256=i['NRO']['sha256'],base_commit=i['composition_commit'],runtime=objects,changed_runtime=changed,provider_commit='52e615d085eecf6496a3735d33059539ee93c069',objects_recompiled_during_composition=1,unchanged_runtime_objects=65,status='LINK CHECK_NRO ELF_TO_NRO PASS; REVIEW ISA PENDING',review='PENDING',ISA='PENDING',FTP=False)
for k,n in [('NRO',T+'.nro'),('ELF',T+'-nx2.elf')]:i[k]=dict(name=n,bytes=(O/n).stat().st_size,sha256=sha(O/n))
i['build_id']=(O/(T+'.nro')).read_bytes()[0x40:0x50].hex();dump('identity-effective.json',i);dump('receipt.json',i);print('LINK CHECK_NRO ELF_TO_NRO PASS',i['NRO'],flush=True)
