from pathlib import Path
import subprocess,tarfile,io,json,hashlib,shutil
R=Path('/mnt/v/masseffect/me1-sw2');W=R/'out/wt-e2-fixed';C='59e6f0534bb8a217da39e127a8b58a2824a3471d';T=Path('/tmp/me1-build/t2030');T.mkdir(exist_ok=True,parents=True);S=T/'source';S.mkdir(exist_ok=True);O=R/'out/t2030-fast-path';O.mkdir(exist_ok=True);D=O/'linux-objects';D.mkdir(exist_ok=True)
assert shutil.disk_usage('/mnt/c').free>40e9 and shutil.disk_usage('/mnt/v').free>40e9
with tarfile.open(fileobj=io.BytesIO(subprocess.check_output(['git','-C',str(R),'archive',C,'runtime','scripts/t1987']))) as f:f.extractall(S,filter='data')
incs=['-I'+str(p) for p in [S/'runtime/switch/source',S/'runtime/switch/savedata',S/'runtime/bare',Path('/tmp/me1-build/t1958/final-src/runtime/bare'),R/'out/codex-imports/final']]
rows=[]
for n in ['lift_dispatch','lift_fast_libc','lift_heap','lift_heap_core','lift_sync','lift_equeue','lift_videoout','sw_trampoline']:
 src=S/'runtime/switch/source'/(n+('.S' if n=='sw_trampoline' else '.c'));obj=D/(n+'.o');dep=T/(n+'.d');rec=D/(n+'.receipt.json')
 cmd=['aarch64-linux-gnu-gcc','-O2','-falign-functions=16','-pthread','-fshort-wchar','-DME1_HOST_BENCH','-DME1_SERVICE_TEST','-ffunction-sections','-fdata-sections',*incs,'-c',str(src),'-o',str(obj),'-MMD','-MF',str(dep)]
 wrapped=['python3',str(S/'scripts/t1987/compile_with_receipt.py'),'--object',str(obj),'--output-receipt',str(rec),'--source-repo',str(R),'--source-commit',C,'--source',str(src.relative_to(S))+'='+str(src),'--depfile',str(dep),'--depfile-repo-root',str(S),'--',*cmd]
 p=subprocess.run(wrapped,capture_output=True,text=True);(D/(n+'.log')).write_text(p.stdout+p.stderr);assert p.returncode==0,(n,p.stderr[-2000:]);rows.append(dict(object=str(obj),sha256=hashlib.sha256(obj.read_bytes()).hexdigest(),receipt=str(rec)));print(n,'PASS',flush=True)
for task in ['2013','2020']:
 src=W/('scripts/t'+task+'/run.py');s=src.read_text().replace("/tmp/me1-build/t"+task,"/tmp/me1-build/t2030-bank"+task).replace("out/t2013-fast-bridge","out/t2030-bank2013").replace("out/t2020-real-dispatch","out/t2030-bank2020")
 script=T/('run'+task+'.py');script.write_text(s);shutil.copyfile(W/('scripts/t'+task+'/bank.c'),T/'bank.c');shutil.copyfile(W/('scripts/t'+task+'/registers.S'),T/'registers.S');p=subprocess.run(['python3',str(script),C,str(D)],capture_output=True,text=True);(O/('bank'+task+'.log')).write_text(p.stdout+p.stderr);assert p.returncode==0,p.stdout+p.stderr;print('BANK'+task,p.stdout,flush=True)
(O/'receipt.json').write_text(json.dumps(dict(task='T2030',production_commit=C,status='PASS_LINUX_EFFECTIVE_OBJECT_BANKS',objects=rows,banks=['T2013','T2020 corrected T2031'],limits='Linux test objects with ME1_SERVICE_TEST; final Switch objects still required; no NRO or global provenance PASS'),indent=2)+'\n')
