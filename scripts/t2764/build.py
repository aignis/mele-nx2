from pathlib import Path
import subprocess,sys,json,hashlib,tarfile,io,shutil
R=Path('/mnt/v/masseffect/me1-sw2');C=sys.argv[1];O=R/'out/t2764';S=O/'source';T=Path('/tmp/me1-build/t2764');S.mkdir(parents=True,exist_ok=True);T.mkdir(parents=True,exist_ok=True)
b=subprocess.check_output(['git','-C',str(R),'archive',C,'runtime','scripts/t1987','scripts/t2764']);tarfile.open(fileobj=io.BytesIO(b)).extractall(S,filter='data')
sys.path.insert(0,str(S/'scripts/t1987'));from compile_with_receipt import compile_with_receipt
rows=[]
for n,recpath,old in [('lift_overlay','out/t2745/lift_overlay.receipt.json','out/t2745/source'),('r0v3_capture','out/t2736/r0v3_capture.o.receipt.json','/tmp/me1-build/t2736/source')]:
 rec=json.loads((R/recpath).read_text());cmd=[v.replace(str(R/old),str(S)) for v in rec['command']];gp='runtime/switch/source/'+n+'.c' if n=='lift_overlay' else 'runtime/switch/source/t2736/capture.cpp';
 if n=='r0v3_capture':
  cmd=[v.replace('/tmp/me1-build/t2736/source',str(R/'out/t2736/source')) if not v.startswith('-DR0V3_SOURCE_COMMIT=') else '-DR0V3_SOURCE_COMMIT='+chr(34)+C+chr(34) for v in rec['command']]
  cmd[cmd.index('-c')+1]=str(S/gp)
  hook=R/'out/t2736/source/renderer/base133/layers/01/t2736_hooks.h';assert hook.read_bytes()==subprocess.check_output(['git','-C',str(R),'show','ed998905:renderer/base133/layers/01/t2736_hooks.h'])
 obj=T/(n+'.o');dep=T/(n+'.d');cmd[cmd.index('-o')+1]=str(obj);cmd[cmd.index('-MF')+1]=str(dep)
 probe=cmd.copy();probe[probe.index('-c')]='-M';probe[probe.index('-o')+1]=str(T/'deps');p=subprocess.run(probe,capture_output=True,text=True);assert p.returncode==0,p.stderr
 paths=dep.read_text().replace('\\\n',' ').split(':',1)[1].split();headers=[(Path(p).relative_to(S).as_posix(),p)for p in paths if Path(p).is_file() and Path(p).is_relative_to(S) and Path(p)!=S/gp]
 receipt,rc,stdout,stderr=compile_with_receipt(object_path=str(obj),receipt_path=str(O/(n+'.receipt.json')),command=cmd,source_repo=str(R),source_commit=C,sources=[(gp,str(S/gp))],headers=headers,depfile=str(dep),depfile_repo_root=str(S));(O/(n+'.log')).write_text(stdout+stderr);assert rc==0,stderr;shutil.copy2(obj,O/obj.name)
 rows.append(dict(object=str(O/obj.name),sha256=hashlib.sha256(obj.read_bytes()).hexdigest(),receipt=str(O/(n+'.receipt.json'))));print(n,'PASS',flush=True)
(O/'recipe.json').write_text(json.dumps(dict(task='T2764',source_commit=C,objects=rows,instructions='Replace lift_overlay.o and directly linked r0v3_capture.o from T2760. Preserve its 187-member renderer archive unchanged. Do not mix calibration overlay or NRO. Prefix closure never means Vulkan replay or Owners reproduction.'),indent=2)+'\n')
