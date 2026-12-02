from pathlib import Path
import subprocess,sys,json,tarfile,io,shutil,hashlib
repo='/mnt/v/masseffect/me1-sw2';git=['git','--git-dir='+repo+'/.git'];commit=sys.argv[1];r=Path(sys.argv[2]);o=Path(repo)/'out/t2278-menu';w=Path('/tmp/me1-build/t2278');source=o/'source';o.mkdir(exist_ok=True);w.mkdir(parents=True,exist_ok=True);source.mkdir(exist_ok=True)
assert all(shutil.disk_usage(p).free>40*1024**3 for p in ['/mnt/c','/mnt/v','/tmp'])
b=subprocess.check_output([*git,'archive',commit,'runtime','scripts/t1987/compile_with_receipt.py'])
with tarfile.open(fileobj=io.BytesIO(b)) as t:t.extractall(source,filter='data')
logs=[]
for enabled in (0,1):
 cmd=['clang-19','-std=gnu11','-g','-fsanitize=address,undefined','-DLIFT_RUNTIME_TRACE='+str(enabled),'-I'+str(source/'runtime/switch/source'),str(r/'scripts/t2278/test.c'),'-o',str(w/f'test{enabled}')]
 subprocess.run(cmd,check=True);p=subprocess.run([str(w/f'test{enabled}')],text=True,capture_output=True,check=True);logs.append(p.stdout);print(p.stdout,end='')
(o/'tests.log').write_text(''.join(logs))
rec=json.loads(Path(repo+'/out/t2247-trace-controller/lift_overlay.compile.json').read_text());print('receipt keys',list(rec),flush=True)
(o/'prior-receipt.json').write_text(json.dumps(rec))
sys.path.insert(0,str(source/'scripts/t1987'));from compile_with_receipt import compile_with_receipt
cmd=[x.replace('/mnt/v/masseffect/wt-e1-plan-runtime',str(source)) for x in rec['command']]
for flag,suffix in [('-o','.o'),('-MF','.d')]:cmd[cmd.index(flag)+1]=str(w/('lift_overlay'+suffix))
cmd[cmd.index('-c')+1]=str(source/'runtime/switch/source/lift_overlay.c')
receipt,rc,stdout,stderr=compile_with_receipt(object_path=str(w/'lift_overlay.o'),receipt_path=str(o/'lift_overlay.compile.json'),command=cmd,source_repo=repo,source_commit=commit,sources=[('runtime/switch/source/lift_overlay.c',str(source/'runtime/switch/source/lift_overlay.c'))],depfile=str(w/'lift_overlay.d'),depfile_repo_root=str(source))
(o/'switch.log').write_text(stdout+stderr);assert rc==0,stderr[-2000:]
assert all(x['git_blob_sha256']==x['sha256_before']==x['sha256_after'] for x in receipt['sources']+receipt['headers'])
shutil.copy2(w/'lift_overlay.o',o/'lift_overlay.o')
(o/'object.json').write_text(json.dumps(dict(source_commit=commit,path=str(o/'lift_overlay.o'),sha256=hashlib.sha256((o/'lift_overlay.o').read_bytes()).hexdigest(),receipt=str(o/'lift_overlay.compile.json')),indent=2)+'\n');print('PASS Switch lift_overlay.o source/header/blob receipt')
