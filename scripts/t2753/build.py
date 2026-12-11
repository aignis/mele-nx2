from pathlib import Path
import subprocess,sys,json,hashlib,tarfile,io,shutil,os
W=Path(__file__).resolve().parents[2];R=Path('/mnt/v/masseffect/me1-sw2');O=R/'out/t2753';O.mkdir(exist_ok=True);T=Path('/tmp/me1-build/t2753');T.mkdir(exist_ok=True,parents=True)
G=['git','--git-dir='+str(R/'.git/worktrees/t2432-collector'),'--work-tree='+str(W)];C=subprocess.check_output(G+['rev-parse','HEAD'],text=True).strip();S=O/'source';S.mkdir(exist_ok=True)
with tarfile.open(fileobj=io.BytesIO(subprocess.check_output(G+['archive',C,'scripts/t2715','scripts/t2731','scripts/t2753','scripts/t1987'])))as tar:tar.extractall(S,filter='data')
sys.path.insert(0,str(S/'scripts/t1987'));from compile_with_receipt import compile_with_receipt
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
rows=[]
for task in ['t2715','t2731']:
 D=O/'objects'/task;D.mkdir(parents=True,exist_ok=True);src=S/'scripts'/task/'source'
 # Reuse exact producer flags, replace only committed source snapshot and outputs.
 for name in ['main','drv0']:
  old=json.loads((R/('out/'+task+'/'+name+'-compile-receipt.json')).read_text());cmd=old['command'];gp='scripts/'+task+'/source/'+name+'.cpp';oldsource=cmd[cmd.index('-c')+1];oldroot=str(Path(oldsource).parent);cmd=[x.replace(oldroot,str(src))for x in cmd];obj=T/(task+'-'+name+'.o');dep=T/(task+'-'+name+'.d');cmd[cmd.index('-o')+1]=str(obj);cmd[cmd.index('-MF')+1]=str(dep)
  probe=cmd.copy();probe[probe.index('-c')]='-M';p=subprocess.run(probe,capture_output=True,text=True);assert p.returncode==0,p.stderr
  paths=dep.read_text().replace('\\\n',' ').split(':',1)[1].split();headers=[(Path(p).relative_to(S).as_posix(),p)for p in paths if Path(p).is_file()and Path(p).is_relative_to(S)and Path(p)!=S/gp]
  rec,rc,out,err=compile_with_receipt(object_path=str(obj),receipt_path=str(D/(name+'.receipt.json')),command=cmd,source_repo=str(R),source_commit=C,sources=[(gp,str(S/gp))],headers=headers,depfile=str(dep),depfile_repo_root=str(S));(D/(name+'.log')).write_text(out+err);assert rc==0,err;shutil.copy2(obj,D/(name+'.o'));rows.append(dict(task=task,path=str(D/(name+'.o')),sha256=sha(D/(name+'.o')),receipt=str(D/(name+'.receipt.json'))));print('COMPILE PASS',task,name,flush=True)
 tests=[]
 for mode in ['plain','asan-ubsan','qemu']:
  exe=T/(task+'-'+mode);cmd=(['clang++-19','--target=aarch64-linux-gnu','-std=c++20','-stdlib=libc++','-nostdlib++','-static']if mode=='qemu'else['clang++-19','-std=c++20']+(['-fsanitize=address,undefined']if mode=='asan-ubsan'else[]))+['-O1','-g','-I'+str(src),str(S/'scripts/t2753/test.cpp'),'-o',str(exe)]
  p=subprocess.run(cmd,capture_output=True,text=True);assert p.returncode==0,p.stderr;run=(['qemu-aarch64-static','-cpu','max']if mode=='qemu'else[])+[str(exe)];p=subprocess.run(run,capture_output=True,text=True);(D/(mode+'.log')).write_text(p.stdout+p.stderr);assert p.returncode==0,p.stderr;tests.append(dict(mode=mode,command=cmd,run=run,rc=p.returncode,cases=8))
 (D/'tests.json').write_text(json.dumps(tests,indent=2));print('TESTS PASS',task,flush=True)
(O/'objects.json').write_text(json.dumps(dict(commit=C,objects=rows),indent=2));os.environ.update(ME1_DELIVERY_TASK='t2753',ME1_PROBE_INPUT_ROOT='t2753/objects');subprocess.run(['python3',str(W/'scripts/t2745/compose.py'),'probes'],check=True)
