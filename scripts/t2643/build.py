from pathlib import Path
import subprocess,sys,json,tarfile,io,hashlib,shutil
O=Path('/mnt/v/masseffect/me1-sw2/out/t2643');O.mkdir(exist_ok=True);S=O/'source';S.mkdir(exist_ok=True);R=O.parents[1];G=['git','-C',str(R)];commit=subprocess.check_output(G+['rev-parse','f68da6bc'],text=True).strip();sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
for p in ['/mnt/c','/mnt/v','/tmp']:assert shutil.disk_usage(p).free>40*1024**3
with tarfile.open(fileobj=io.BytesIO(subprocess.check_output(G+['archive',commit,'runtime','scripts/t2039','scripts/t2592','scripts/t1987/compile_with_receipt.py'])))as t:t.extractall(S,filter='data')
B=R/'out/t2610-v1';base=json.loads((B/'identity.json').read_text());old={n:next(p for p in base['selected']['switch']if p.endswith('/'+n+'.o'))for n in ['sw_libc_shims','sw_libm_shims']}
for p,h in base['selected']['switch'].items():assert sha(p)==h,p
# Start with the actual F4 Switch compiler flags, changing only source/include/output paths.
original=json.loads((R/'out/t2309-f3/sw_libc_shims.o.receipt.json').read_text())['command'];units=[]
sys.path.insert(0,str(S/'scripts/t1987'));from compile_with_receipt import compile_with_receipt
T=Path(__file__).with_name('transform.py')
for n in old:
 kind='libc'if 'libc'in n else 'libm';gp='runtime/switch/source/sw_libc_shims125.c'if kind=='libc'else 'runtime/bare/libm_shims.c';src=O/(n+'.c');obj=Path('/tmp/me1-build/t2643')/(n+'.o');obj.parent.mkdir(parents=True,exist_ok=True);dep=obj.with_suffix('.o.d')
 cmd=[v.replace('/mnt/v/masseffect/me1-sw2/out/t2309-f3/source',str(S))for v in original];cmd[1:1]=['-I'+str(S/'scripts/t2039')];cmd[cmd.index('-c')+1]=str(src);cmd[cmd.index('-o')+1]=str(obj);cmd[cmd.index('-MF')+1]=str(dep)
 spec=dict(name='Isolated Switch math-ID adaptation',command=['python3',str(T),kind,str(S/gp),str(src)],script=dict(local_path=str(T)),inputs=[dict(git_path=gp,local_path=str(S/gp))],outputs=[str(src)])
 # Materialize before dependency discovery; compile wrapper repeats and records transformation.
 subprocess.run(spec['command'],check=True);probe=cmd.copy();probe[probe.index('-c')]='-M';probe[probe.index('-o')+1]=str(obj)+'.deps';p=subprocess.run(probe,capture_output=True,text=True);assert p.returncode==0,p.stderr[-3000:]
 paths=dep.read_text().replace('\\\n',' ').split(':',1)[1].split();before={p:sha(p)for p in paths if Path(p).is_file()};headers=[(Path(p).resolve().relative_to(S.resolve()).as_posix(),p)for p in before if Path(p).is_relative_to(S)]
 rec,rc,out,err=compile_with_receipt(object_path=str(obj),receipt_path=str(O/(n+'.receipt.json')),command=cmd,source_repo=str(R),source_commit=commit,generated_sources=[str(src)],headers=headers,depfile=str(dep),depfile_repo_root=str(S),transform_specs=[spec]);(O/(n+'.log')).write_text(out+err);assert rc==0,err[-3000:];assert all(sha(p)==h for p,h in before.items());assert all(x['git_blob_sha256']==x['sha256_before']==x['sha256_after']for x in rec['headers']);shutil.copy2(obj,O/(n+'.o'));units.append(dict(name=n,command=cmd,sha256=sha(O/(n+'.o')),transform=spec));print('PASS',n,flush=True)
(O/'compile-recipe.json').write_text(json.dumps(dict(commit=commit,units=units,base_identity_sha256=sha(B/'identity.json'),old=old),indent=2))
