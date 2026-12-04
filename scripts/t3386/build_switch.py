from pathlib import Path
import subprocess,json,sys,hashlib,tarfile,io,shutil
R=Path('/mnt/v/masseffect/me1-sw2');O=R/'out/t3386';B=Path('/tmp/me1-build/t3386-switch');S=B/'source';S.mkdir(parents=True,exist_ok=True);C=sys.argv[1];G=['git','--git-dir='+str(R/'.git')];sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
with tarfile.open(fileobj=io.BytesIO(subprocess.check_output(G+['archive',C,'scripts/t3386','scripts/t1987/compile_with_receipt.py'])))as t:t.extractall(S,filter='data')
rows=[]
for n,base in [('lift_threads','switch_threads'),('sw_libc_shims','switch_shim')]:
 d=json.loads((O/(base+'-base-receipt.json')).read_text());h=S/'scripts/t3386/switch_headers'/base;src=S/('scripts/t3386/switch_'+n+'.c');obj=B/('switch-'+n+'.o');dep=B/(n+'.d');flags=[];old=d['command'];i=1
 while i<len(old):
  x=old[i]
  if x in ['-c','-o','-MF']:i+=2;continue
  if x.startswith('-I') and not x.startswith('-I/opt/'):i+=1;continue
  if x in ['-MMD','-MD','-MP']:i+=1;continue
  flags.append(x);i+=1
 flags+=['-DME1_COOP_DRAW_PRIORITY=1']+['-I'+str(h/x)for x in ['runtime/bare','runtime/switch/source','runtime/switch/profiler','runtime/switch/savedata']]+['-I'+str(R/x)for x in ['out/codex-imports/final','out/pd3-gen','out/lift-gen']]
 cmd=[old[0],*flags,'-MMD','-MF',str(dep),'-c',str(src),'-o',str(obj)]
 wrap=['python3',str(S/'scripts/t1987/compile_with_receipt.py'),'--object',str(obj),'--output-receipt',str(O/('switch-'+n+'.receipt.json')),'--source-repo',str(R),'--source-commit',C,'--source','scripts/t3386/switch_'+n+'.c='+str(src),'--depfile',str(dep),'--depfile-repo-root',str(S),'--',*cmd]
 q=subprocess.run(wrap,capture_output=True,text=True,timeout=120);(O/('switch-'+n+'-build.log')).write_text(q.stdout+q.stderr);assert q.returncode==0,q.stderr[-3000:];new=json.loads((O/('switch-'+n+'.receipt.json')).read_text());assert all(x['sha256_before']==x['sha256_after']==x.get('git_blob_sha256')for x in new['sources']+new['headers']);dest=O/('switch-'+n+'.o');shutil.copyfile(obj,dest);assert sha(dest)==new['object']['sha256'];rows.append(dict(name=n,path=str(dest),sha256=sha(dest),receipt=str(O/('switch-'+n+'.receipt.json')),receipt_sha256=sha(O/('switch-'+n+'.receipt.json')),sources_headers=len(new['sources']+new['headers']),source_commit=C));print(n,'PASS',sha(dest),flush=True)
ar='/opt/devkitpro/devkitA64/bin/aarch64-none-elf-ar';a=O/'libt3386-runtime.a';subprocess.run([ar,'rcs',str(a),*[r['path']for r in rows]],check=True);members=subprocess.check_output([ar,'t',str(a)],text=True).splitlines();assert members==['switch-lift_threads.o','switch-sw_libc_shims.o']
for r in rows:assert hashlib.sha256(subprocess.check_output([ar,'p',str(a),Path(r['path']).name])).hexdigest()==r['sha256']
x=dict(task='T3386',status='PASS_NEW_SWITCH_OBJECTS_NOT_NRO',commit=C,selector='ME1_COOP_DRAW_PRIORITY=1; source default OFF',objects=rows,archive=dict(path=str(a),sha256=sha(a),members=members),control='out/t3264/T3264-OFF-ME1.nro',control_sha256='92df15994906d3a939c3ea4fbbb4b57a7919f9cd1586b2e63cae67b8e746782f',limits=['Replace only corresponding objects in E2 composition. Preserve all other selected control objects.','Native-2core flags retained; cooperative fiber path only active in cooperative mode.','No NRO, final ISA or IME gate verdict.']);(O/'switch-objects.json').write_text(json.dumps(x,indent=2));print(x['status'],flush=True)
