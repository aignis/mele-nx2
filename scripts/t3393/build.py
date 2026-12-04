"""Build one IME-only main and link it identically into frozen OFF/ON banks."""
import json,subprocess,hashlib,tarfile,io,sys,shutil,copy
from pathlib import Path
R=Path('/mnt/v/masseffect/me1-sw2');W=Path(__file__).resolve().parents[2];O=R/'out/t3393';O.mkdir(exist_ok=True);B=Path('/tmp/me1-build/t3393');S=B/'source';S.mkdir(parents=True,exist_ok=True);F=Path('/mnt/v/masseffect/build/t3393');F.mkdir(parents=True,exist_ok=True);G=['git','--git-dir='+str(R/'.git')];C=sys.argv[1]
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
for p in ['/mnt/c','/mnt/v','/tmp']:assert shutil.disk_usage(p).free>40*1024**3
with tarfile.open(fileobj=io.BytesIO(subprocess.check_output(G+['archive',C,'scripts/t3393','scripts/t1987/compile_with_receipt.py'])))as t:t.extractall(S,filter='data')
cmd=['aarch64-linux-gnu-gcc','-g','-O2','-pthread','-fshort-wchar','-DME1_HOST_BENCH','-DME1_HOST_REAL_OODLE','-DT3393_IME_GATE=1','-I'+str(S/'scripts/t3393/source'),'-I'+str(R/'out/codex-imports/final'),'-I'+str(R/'out/pd3-gen'),'-c',str(S/'scripts/t3393/source/main.c'),'-o',str(B/'main.o'),'-MMD','-MF',str(B/'main.d')]
wrap=['python3',str(S/'scripts/t1987/compile_with_receipt.py'),'--object',str(B/'main.o'),'--output-receipt',str(O/'main.receipt.json'),'--source-repo',str(R),'--source-commit',C,'--source','scripts/t3393/source/main.c='+str(S/'scripts/t3393/source/main.c'),'--depfile',str(B/'main.d'),'--depfile-repo-root',str(S),'--',*cmd]
p=subprocess.run(wrap,capture_output=True,text=True);(O/'compile.log').write_text(p.stdout+p.stderr);assert p.returncode==0,p.stderr[-3000:]
rec=json.loads((O/'main.receipt.json').read_text());assert all(x['git_blob_sha256']==x['sha256_before']==x['sha256_after']for x in rec['sources']+rec['headers'])
oldcomp=json.loads((R/'out/t2048-thor-f1/main-composition.json').read_text());oldparts=oldcomp['inputs'];parts=[]
for p,h in oldparts.items():
 assert sha(p)==h
 parts.append(str(B/'main.o')if Path(p).name=='main.o'else p)
combined=O/'main-effective.o';subprocess.run(['aarch64-linux-gnu-gcc','-r',*parts,'-o',str(combined)],check=True)
shutil.copyfile(B/'main.o',O/'main.o')
def symbols(p):return {x.split()[-1]:int(x.split()[0],16)for x in subprocess.check_output(['aarch64-linux-gnu-nm',str(p)],text=True).splitlines()if len(x.split())==3}
sys.path.insert(0,str(W/'scripts/t2041'));from elf import read
records=[]
for label,folder in [('control','t2592-thor-01'),('candidate','t3359')]:
 root=R/'out'/folder;m=json.loads((root/'thor-manifest.json').read_text());expected={x['path']:x['sha256']for x in m['retained_inputs']};assert sha(root/'thor.elf')==m['binary']['sha256']
 originalcmd=json.loads((root/'recipe.json').read_text())['on']['link']if label=='control'else m['link_command'];cmd=originalcmd.copy();old=next(p for p in cmd if p.endswith('/main-effective.o'));assert sha(old)==expected[old]
 for p in cmd:
  if p.endswith(('.o','.a')):assert sha(p)==expected[p],p
 exe=F/(label+'.elf');cmd=[str(combined)if p==old else p for p in cmd];cmd[cmd.index('-o')+1]=str(exe);cmd=[('-Wl,-Map,'+str(F/(label+'.map'))if x.startswith('-Wl,-Map')else x)for x in cmd]
 p=subprocess.run(cmd,capture_output=True,text=True);(O/(label+'-link.log')).write_text(p.stdout+p.stderr);assert p.returncode==0,p.stderr[-2500:]
 new=symbols(exe);before=symbols(root/'thor.elf');binary,_,_,ph=read(exe)
 for row in m['application_probes']+m['task_probes']:
  row['host_pc']=hex(new[row['symbol']]+int(row['host_pc'],16)-before[row['symbol']])
 row=m['ret_probe'];row['host_pc']=hex(new[row['success_symbol']]+int(row['host_pc'],16)-before[row['success_symbol']]);row['success_host_pc']=hex(new[row['success_symbol']])
 for row in m['application_probes']+m['task_probes']+[m['ret_probe']]:
  address=int(row['host_pc'],16);seg=next(p for p in ph if p[0]==1 and p[3]<=address< p[3]+p[5]);off=seg[2]+address-seg[3];assert int.from_bytes(binary[off:off+4],'little')==int(row['original'],16)
 target=O/(label+'.elf');shutil.copyfile(exe,target);shutil.copyfile(F/(label+'.map'),O/(label+'.map'));m['binary']=dict(path=str(target),sha256=sha(target));m['link_command']=cmd
 for row in m['retained_inputs']:
  if row['path']==old:row.update(path=str(combined),sha256=sha(combined))
 (O/(label+'-manifest.json')).write_text(json.dumps(m,indent=2)+'\n');records.append(dict(label=label,elf=m['binary'],old_main=old,main_sha256=sha(combined),retained_inputs=len(expected)-1));print('PASS',label,m['binary'],flush=True)
(O/'build.json').write_text(json.dumps(dict(task='T3393',commit=C,shared_main_sha256=sha(combined),records=records,gate='PENDING_ACCEPTED_T3390_RECIPE',runtime_corpus_delta_unchanged=True,nro_modified=False),indent=2)+'\n')
