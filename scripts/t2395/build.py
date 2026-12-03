"""Reuse T2380 exact ADD+TLS bank; substitute sealed F3 fragments for control."""
import hashlib,json,shutil,subprocess,sys,datetime,re
from pathlib import Path
W=Path(__file__).resolve().parents[2];O=Path('/mnt/v/masseffect/me1-sw2/out/t2395-ring-stress');B=Path('/tmp/me1-build/t2395')
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
def main():
 assert all(shutil.disk_usage(p).free>40*1024**3 for p in ['/mnt/c','/mnt/v','/tmp'])
 O.mkdir(parents=True,exist_ok=True);B.mkdir(parents=True,exist_ok=True);package=O/'arm-package';package.mkdir(exist_ok=True)
 subprocess.run(['python3',str(W/'scripts/t2380/test.py'),str(W),str(O/'baseline')],check=True)
 sys.path.insert(0,str(W/'scripts/t2380'));from compose import body
 comparison=json.loads((W/'metadata/tasks/T2380/comparison.json').read_text());variants={}
 relaxed=Path('/tmp/me1-build/t2380/relaxed.S').read_text();variants['relaxed']=relaxed
 variants['T2390']=Path('/tmp/me1-build/t2380/protected.S').read_text()
 f3=relaxed
 for pc in [0x8fd777,0x8fddb1]:
  row=next(x for x in comparison if x['pc']==hex(pc));assert body(relaxed,pc)==row['F4'];f3=f3.replace(row['F4'],row['F3_AF'],1)
 variants['F3_AF']=f3
 for fn in ['guest_context.S','guest_context_abi.h']:shutil.copyfile(Path('/tmp/me1-build/t2380')/fn,B/fn)
 shutil.copyfile(W/'scripts/t2395/stress.c',B/'stress.c');builds=[]
 for mode,asm in variants.items():
  source=B/(mode+'.S');source.write_text(asm);binary=package/mode
  inputs=[B/'stress.c',source,B/'guest_context.S',B/'guest_context_abi.h'];before={str(p):sha(p) for p in inputs}
  cmd=['aarch64-linux-gnu-gcc','-static','-O2','-pthread','-march=armv8.4-a',str(B/'stress.c'),str(source),str(B/'guest_context.S'),'-o',str(binary)]
  subprocess.run(cmd,check=True,capture_output=True,timeout=60)
  assert all(sha(p)==v for p,v in before.items())
  dis=subprocess.check_output(['aarch64-linux-gnu-objdump','-d',str(binary)],text=True)
  selected=[]
  for fn in ['give_back','observe']:
   at=dis.index('<'+fn+'>:');tail=dis[at:];end=re.search(r'\n[0-9a-f]+ <(?!L_)[^>]+>:',tail);selected.append(tail[:end.start()] if end else tail)
  text='\n'.join(selected);(O/(mode+'.dis')).write_text(text)
  assert text.count('dmb\tish')==dict(relaxed=0,T2390=2,F3_AF=3)[mode]
  if mode=='F3_AF':assert 'ldapr' in text and 'stlr' in text
  builds.append(dict(mode=mode,command=cmd,sources_before_after=before,binary_sha256=sha(binary)))
 shutil.copyfile(W/'scripts/t2395/run_stress.py',package/'run_stress.py')
 manifest=dict(task='T2395',utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),source_identity=json.loads((O/'baseline/source-inputs.json').read_text()),builds=builds,compiler_version=subprocess.check_output(['aarch64-linux-gnu-gcc','--version'],text=True),compiler_sha256=sha(shutil.which('aarch64-linux-gnu-gcc')),additional_inputs={p:sha(W/p) for p in ['scripts/t2395/build.py','scripts/t2395/stress.c','scripts/t2395/run_stress.py']})
 (O/'build.json').write_text(json.dumps(manifest,indent=2)+'\n')
 subprocess.run(['python3',str(package/'run_stress.py'),'--package',str(package),'--out',str(O/'qemu'),'--qemu'],check=True)
if __name__=='__main__':main()
