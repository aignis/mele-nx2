"""T1552 (candidata PARTIAL): exact sealed input composition, no compilation."""
from pathlib import Path
import hashlib,json,subprocess,shutil,os
R=Path('/home/icasula/e2-t1552-compose130'); O=Path('/mnt/v/masseffect/me1-sw2/out/130-bounded-dispatch-prepared'); B=O.parent/'127-jumptable-corpus-prepared'; C=O.parent/'130-bounded-cpu'; P=O.parent/'130-partial-stop'; T='130-bounded-dispatch-ME1'; SW=R/'runtime/switch'; BUILD=SW/('build-'+T)
def sha(p):
 h=hashlib.sha256()
 with Path(p).open('rb') as f:
  for b in iter(lambda:f.read(4*1024*1024),b''):h.update(b)
 return h.hexdigest()
def read(p):return json.loads(Path(p).read_text())
def dump(n,v):(O/n).write_text(json.dumps(v,indent=2)+'\n')
def verify(p,h):assert sha(p)==h,str(p)
def main():
 b=read(B/'identity-effective.json'); c=read(C/'composition-binding.json'); cr=read(C/'receipt.json'); p=read(P/'composition-binding.json'); pr=read(P/'receipt.json')
 assert cr['ready'] and pr['runtime_ready']; assert not cr['soft_flags'] and not cr['clean']
 assert cr['commit']=='22c9557f1713b7a3ce89f129bf1712f157905ace'
 assert c['base_commit']==p['base']==pr['base']==b['composition_commit']=='5ce95f6db23c1c0180348f743682a760ce8244b1'
 assert cr['runtime_commit']==c['runtime_commit']==p['commit']==pr['commit']=='7c9b52fe264d35cfae5b21ac243efbd658336d56'
 assert cr['coverage']['certified_local_rows']==208110
 for name,v in read(C/'manifest.json').items():verify(C/name,v['sha256'])
 for line in (P/'SHA256SUMS').read_text().splitlines():
  h,n=line.split(None,1);verify(P/n.lstrip('*'),h)
 verify(P/'composition-binding.json',pr['binding_sha256'])
 assert 'partial-mode.h' in (C/'RECIPE.txt').read_text()
 for path,h in b['corpus'].items():verify(path,h)
 for path,h in b['effective_archives'].items():verify(path,h)
 for path,v in b['configs'].items():verify(path,v['sha256'])
 assert not (SW/(T+'.nro')).exists() and not (SW/(T+'.elf')).exists(),'clean final link required'
 BUILD.mkdir(exist_ok=True)
 original=Path('/home/icasula/e2-t1516-compose127/runtime/switch/build-127-jumptable-corpus-ME1')
 objects={}
 for n,h in b['runtime'].items():
  verify(original/n,h);shutil.copy2(original/n,BUILD/n);objects[n]=h
 for group in ('replacements','additions'):
  for n,h in p[group].items():
   if n in c['omit_runtime_additions']:continue
   verify(P/'binary'/n,h);shutil.copy2(P/'binary'/n,BUILD/n);objects[n]=h
 for n,h in c['additions'].items():
  assert n not in objects;verify(C/'objects'/n,h);shutil.copy2(C/'objects'/n,BUILD/n);objects[n]=h
 assert 'safe_dispatch_guest.o' not in objects and 'bare_dispatch_guest.o' in objects and len(objects)==70
 byref={x['reference']:x for x in c['corpus']}; assert set(byref)==set(b['corpus']) and len(byref)==466
 corpus={}; lines=[]
 for path in (B/'corpus.rsp').read_text().splitlines():
  x=byref[path];assert x['reference_sha256']==b['corpus'][path] and x['off_equivalent'] and x['outside_hooks_exact']
  obj=C/x['package_object'];verify(obj,x['object_sha256']);lines.append(str(obj));corpus[str(obj)]=x['object_sha256']
 (O/'corpus.rsp').write_text('\n'.join(lines)+'\n')
 scripts=[(C/x).resolve() for x in c['metadata_linker_scripts']]; assert len(scripts)==2 and all(x.is_file() for x in scripts)
 shutil.copy2(original.parent/'127-jumptable-corpus-ME1.nacp',SW/(T+'.nacp'))
 link=read(B/'link-command.json');cmd=[x.replace('127-jumptable-corpus-ME1',T) for x in link['command']]
 cmd=[('SWITCH_CORPUS_RSP='+str(O/'corpus.rsp')) if x.startswith('SWITCH_CORPUS_RSP=') else x for x in cmd]
 cmd[1]='MAKE=make '+' '.join('-o '+n for n in objects)
 spec=Path('/opt/devkitpro/libnx/switch.specs'); custom=O/'switch-metadata.specs';custom.write_text(spec.read_text().replace('-T %:getenv(DEVKITPRO /libnx/switch.ld) ',''))
 cmd+=['SWITCH_SPECS='+str(custom),'OFILES='+' '.join(objects),'LINK_GC_FLAG=-Wl,--no-gc-sections '+' '.join('-Wl,-T,'+str(x) for x in scripts)+' -Wl,-T,/opt/devkitpro/libnx/switch.ld']
 env=os.environ.copy();env.update(link['env']);link['env']['T1552_CORPUS_RECEIPT']=str(C/'receipt.json');env['T1552_CORPUS_RECEIPT']=str(C/'receipt.json');dump('link-command.json',dict(command=cmd,env=link['env'],cwd=str(SW)))
 dump('selected-inputs.json',dict(runtime=objects,corpus=corpus,archives=b['effective_archives'],metadata={str(x):sha(x) for x in scripts},cpu_receipt_sha256=sha(C/'receipt.json'),runtime_receipt_sha256=sha(P/'receipt.json'),partial_header_sha256=sha(P/'partial-mode.h')))
 with (O/'run-link.log').open('w') as f:subprocess.run(cmd,cwd=SW,env=env,stdout=f,stderr=subprocess.STDOUT,check=True)
 finish(objects,b,cr,pr)

def finish(objects,b,cr,pr):
 assert objects=={x.name:sha(x) for x in BUILD.glob('*.o')},'objects changed/recompiled'
 for src in (SW/(T+'.nro'),SW/(T+'.elf'),BUILD/(T+'-nx2.elf'),BUILD/(T+'.map')):shutil.copy2(src,O/src.name)
 with (O/'validate_link.json').open('w') as f:subprocess.run(['python3',str(C/'tests/validate_link.py'),str(O/(T+'.elf')),str(C)],stdout=f,check=True)
 with (O/'check_nro.log').open('w') as f:subprocess.run(['python3',str(R/'scripts/check_nro.py'),str(O/(T+'.nro')),str(O/(T+'-nx2.elf'))],stdout=f,stderr=subprocess.STDOUT,check=True)
 subprocess.run(['/opt/devkitpro/tools/bin/elf2nro',str(O/(T+'-nx2.elf')),str(O/'binary/converted.nro'),'--nacp='+str(SW/(T+'.nacp'))],check=True)
 assert sha(O/'binary/converted.nro')==sha(O/(T+'.nro'))
 ident=dict(b); ident.update(task='T1552 (candidata PARTIAL)',composition_commit=subprocess.check_output(['git','-C',str(R),'rev-parse','HEAD'],text=True).strip(),branch='e2/t1552-compose130',base_commit=b['composition_commit'],base_nro_sha256=b['NRO']['sha256'],cpu_commit=cr['commit'],runtime_commit=pr['commit'],runtime=objects,corpus=corpus,changed_runtime={n:h for n,h in objects.items() if b['runtime'].get(n)!=h},cpu_receipt_sha256=sha(C/'receipt.json'),runtime_receipt_sha256=sha(P/'receipt.json'),mode='PARTIAL',teardown='FORBIDDEN',quiescence='UNKNOWN',soft_flags=False,clean=False,coverage=cr['coverage'],qemu=read(C/'qemu-results.json'),qemu_reused=True,objects_recompiled_during_composition=0,review='PENDING',ISA='PENDING',FTP=False,status='LINK CHECK_NRO PASS; CONTROLS PENDING; REVIEW ISA PENDING',limitations=cr['limitations'])
 for key,n in [('NRO',T+'.nro'),('ELF',T+'-nx2.elf'),('unstripped_ELF',T+'.elf')]:ident[key]=dict(name=n,bytes=(O/n).stat().st_size,sha256=sha(O/n))
 dump('identity-effective.json',ident)
 print('LINK CHECK_NRO ELF_TO_NRO PASS',ident['NRO'],flush=True)
if __name__=='__main__':
 import sys
 if '--finish-linked' in sys.argv:
  # Resume only verification/publication of the exact bound sealed link.
  selected=read(O/'selected-inputs.json'); objects=selected['runtime']
  for n,h in objects.items():verify(BUILD/n,h)
  for group in ('corpus','archives','metadata'):
   for path,h in selected[group].items():verify(path,h)
  verify(C/'receipt.json',selected['cpu_receipt_sha256']);verify(P/'receipt.json',selected['runtime_receipt_sha256'])
  finish(objects,read(B/'identity-effective.json'),read(C/'receipt.json'),read(P/'receipt.json'))
 else:main()
