from pathlib import Path
import subprocess,sys,json,hashlib,tarfile,io,shutil
R=Path('/mnt/v/masseffect/me1-sw2');C=sys.argv[1];O=R/'out/t2763';S=O/'source';T=Path('/tmp/me1-build/t2763');S.mkdir(parents=True,exist_ok=True);T.mkdir(parents=True,exist_ok=True)
b=subprocess.check_output(['git','-C',str(R),'archive',C,'runtime','scripts/t1987','scripts/t2763']);tarfile.open(fileobj=io.BytesIO(b)).extractall(S,filter='data')
sys.path.insert(0,str(S/'scripts/t1987'));from compile_with_receipt import compile_with_receipt
rows=[]
for n,recpath,old in [('lift_overlay','out/t2745/lift_overlay.receipt.json','out/t2745/source'),('lift_calibration_switch','out/t2734/lift_calibration_switch.receipt.json','out/t2734/source')]:
 rec=json.loads((R/recpath).read_text());cmd=[v.replace(str(R/old),str(S)) for v in rec['command']];gp='runtime/switch/source/'+n+'.c';obj=T/(n+'.o');dep=T/(n+'.d');cmd[cmd.index('-o')+1]=str(obj);cmd[cmd.index('-MF')+1]=str(dep)
 probe=cmd.copy();probe[probe.index('-c')]='-M';probe[probe.index('-o')+1]=str(T/'deps');p=subprocess.run(probe,capture_output=True,text=True);assert p.returncode==0,p.stderr
 paths=dep.read_text().replace('\\\n',' ').split(':',1)[1].split();headers=[(Path(p).relative_to(S).as_posix(),p)for p in paths if Path(p).is_file() and Path(p).is_relative_to(S) and Path(p)!=S/gp]
 receipt,rc,stdout,stderr=compile_with_receipt(object_path=str(obj),receipt_path=str(O/(n+'.receipt.json')),command=cmd,source_repo=str(R),source_commit=C,sources=[(gp,str(S/gp))],headers=headers,depfile=str(dep),depfile_repo_root=str(S));(O/(n+'.log')).write_text(stdout+stderr);assert rc==0,stderr;shutil.copy2(obj,O/obj.name)
 rows.append(dict(object=str(O/obj.name),sha256=hashlib.sha256(obj.read_bytes()).hexdigest(),receipt=str(O/(n+'.receipt.json'))));print(n,'PASS',flush=True)
(O/'recipe.json').write_text(json.dumps(dict(task='T2763',source_commit=C,objects=rows,instructions='Replace lift_overlay.o and lift_calibration_switch.o from T2759; retain lift_calibration.o and generated layout. No NRO composed. Status validity is capture only, never scene readiness.'),indent=2)+'\n')
