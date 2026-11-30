"""T1503 (enlace final). Prepare exact base; link only after CPU producer ready."""
from pathlib import Path
import hashlib,json,subprocess,shutil,os,argparse
R=Path('/home/icasula/e2-t1497-compose126');O=Path('/mnt/v/masseffect/me1-sw2/out/126-jumptable-savedata-prepared');B=O.parent/'125-indirect-savedata-prepared';S=O.parent/'126-savedata-fix';C=O.parent/'126-cpu-jumptable';T='126-jumptable-savedata-ME1';SW=R/'runtime/switch';BUILD=SW/('build-'+T);OLD=Path('/home/icasula/e2-t1476-compose125/runtime/switch/build-125-indirect-savedata-ME1')
def sha(p):
 h=hashlib.sha256()
 with Path(p).open('rb') as f:
  for b in iter(lambda:f.read(4*1024*1024),b''):h.update(b)
 return h.hexdigest()
def read(p):return json.loads(Path(p).read_text(encoding='utf-8-sig'))
def dump(n,v):(O/n).write_text(json.dumps(v,indent=2)+'\n')
def manifest(p):
 rows=[]
 for line in (p/'SHA256SUMS').read_text().splitlines():
  h,n=line.split(None,1);assert sha(p/n.lstrip('*'))==h,n;rows.append(n)
 return len(rows)
a=argparse.ArgumentParser();a.add_argument('--cpu-object',type=Path);args=a.parse_args();i=read(B/'identity-effective.json')
assert i['NRO']['sha256']=='c0da5cb368864628d648373cfe63e8b105aa643d84abcfc3d178aa2035995944'
checks=dict(base_manifest=manifest(B),savedata_manifest=manifest(S))
for key in ('ELF','NRO'):assert sha(B/i[key]['name'])==i[key]['sha256']
bind=read(S/'binding.json');assert bind['effective_nro']==i['NRO']['sha256'];assert bind['effective_shim_object']==i['runtime']['sw_libc_shims.o'];assert read(S/'verification.json')['result']=='PASS'
BUILD.mkdir(exist_ok=True)
assert not (SW/(T+'.nro')).exists() and not (BUILD/(T+'-nx2.elf')).exists(),'clean link required'
for n,h in i['runtime'].items():assert sha(OLD/n)==h;shutil.copy2(OLD/n,BUILD/n)
assert set(bind['objects'])=={'lift_savedata.o','lift_savedata_psf.o','psf.o'}
for n,h in bind['objects'].items():assert sha(S/'objects'/n)==h;shutil.copy2(S/'objects'/n,BUILD/n)
for p,h in i['corpus'].items():assert sha(p)==h,p
for p,h in i['effective_archives'].items():assert sha(p)==h,p
for p,v in i['configs'].items():assert sha(p)==v['sha256'],p
shutil.copy2(B/'test-preset.json',O/'test-preset.json');shutil.copy2(OLD.parent/'125-indirect-savedata-ME1.nacp',SW/(T+'.nacp'))
objects={p.name:sha(p) for p in BUILD.glob('*.o')};assert len(objects)==66
changed={n:h for n,h in objects.items() if h!=i['runtime'][n]};assert set(changed)==set(bind['objects'])
dump('preparation.json',dict(task='T1503 (enlace final)',status='BASE AND SAVEDATA STAGED; CPU REQUIRED',base_commit=i['composition_commit'],base_nro=i['NRO'],worktree=str(R),branch='e2/t1503-compose126',checks=checks,runtime=objects,changed_runtime=changed,unchanged_runtime=63,cpu_ready=(C/'receipt.json').exists(),audit_preserved=str(O.parent/'126-jumptable-audit'),FTP=False))
print('PREPARED base125 + savedata; 63 runtime objects unchanged',flush=True)
if not args.cpu_object:raise SystemExit(0)
cpu=read(C/'receipt.json');assert cpu.get('ready') is True,'CPU receipt not ready';manifest(C)
assert cpu['commit']=='5faab927c46e01b20eb43d0d16452fcb90b3f0e7' and cpu['reference_nro']==i['NRO']
assert cpu['runtime_changed'] is False and cpu['global_dispatch_changed'] is False and cpu['optional_changes_included'] is False
assert cpu['qemu']['status']=='PASS' and cpu['qemu']['cases']==32 and not cpu['qemu']['failures']
rep=cpu['replacements'];assert len(rep)==1 and sha(args.cpu_object)==rep[0]['sha256'] and sha(rep[0]['reference_path'])==rep[0]['reference_sha256']
assert args.cpu_object.is_file() and args.cpu_object.name=='code_111.o';assert str(args.cpu_object.resolve()).startswith(str(C.resolve())+'/')
corpus=dict(i['corpus']);old=next(p for p in corpus if p.endswith('/code_111.o'));del corpus[old];corpus[str(args.cpu_object)]=sha(args.cpu_object)
rsp=O/'corpus.rsp';rsp.write_text('\n'.join(str(args.cpu_object) if p==old else p for p in i['corpus'])+'\n')
link=read(B/'link-command.json');cmd=[x.replace('125-indirect-savedata-ME1',T) for x in link['command']];cmd=[('SWITCH_CORPUS_RSP='+str(rsp)) if x.startswith('SWITCH_CORPUS_RSP=') else x for x in cmd];env=os.environ.copy();env.update(link['env']);env['T1503_CORPUS_RECEIPT']=str(C/'receipt.json');link['env']['T1503_CORPUS_RECEIPT']=str(C/'receipt.json');dump('link-command.json',dict(command=cmd,env=link['env'],cwd=str(SW)))
with (O/'run-link.log').open('w') as f:subprocess.run(cmd,cwd=SW,env=env,stdout=f,stderr=subprocess.STDOUT,check=True)
assert objects=={p.name:sha(p) for p in BUILD.glob('*.o')}
for p in (SW/(T+'.nro'),BUILD/(T+'-nx2.elf'),BUILD/(T+'.map')):shutil.copy2(p,O/p.name)
with (O/'check_nro.log').open('w') as f:subprocess.run(['python3',str(R/'scripts/check_nro.py'),str(O/(T+'.nro')),str(O/(T+'-nx2.elf'))],stdout=f,stderr=subprocess.STDOUT,check=True)
(O/'binary').mkdir(exist_ok=True);subprocess.run(['/opt/devkitpro/tools/bin/elf2nro',str(O/(T+'-nx2.elf')),str(O/'binary/converted.nro'),'--nacp='+str(SW/(T+'.nacp'))],check=True);assert sha(O/'binary/converted.nro')==sha(O/(T+'.nro'))
ident=dict(i);ident.update(task='T1503 (enlace final)',composition_commit=subprocess.check_output(['git','-C',str(R),'rev-parse','HEAD'],text=True).strip(),branch='e2/t1503-compose126',base_commit=i['composition_commit'],base_nro_sha256=i['NRO']['sha256'],runtime=objects,corpus=corpus,cpu_commit=cpu['commit'],savedata_commit='13f7524',cpu_receipt_sha256=sha(C/'receipt.json'),savedata_binding_sha256=sha(S/'binding.json'),build_id=(O/(T+'.nro')).read_bytes()[0x40:0x50].hex(),status='LINK CHECK_NRO PASS; CONTROLS QEMU REVIEW ISA PENDING',review='PENDING',ISA='PENDING',FTP=False)
for key,n in (('NRO',T+'.nro'),('ELF',T+'-nx2.elf')):ident[key]=dict(name=n,bytes=(O/n).stat().st_size,sha256=sha(O/n))
dump('identity-effective.json',ident);print('LINK CHECK_NRO PASS',ident['NRO'],flush=True)
