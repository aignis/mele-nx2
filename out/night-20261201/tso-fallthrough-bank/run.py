from pathlib import Path
import subprocess,json,hashlib,shutil,time,datetime,os
O=Path(__file__).resolve().parent;R=O.parents[2];T=Path('/tmp/me1-build/t1881');T.mkdir(exist_ok=True,parents=True)
repo='/home/icasula/e1-spin-fastpath/src';pre=json.loads((O/'prepublication.json').read_text());commit=pre['commit'];runs=[];receipts=[]
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def run(name,args,timeout=90,allowed=(0,)):
 p=subprocess.run(list(map(str,args)),capture_output=True,text=True,timeout=timeout);(O/(name+'.log')).write_text(p.stdout+p.stderr);runs.append({'name':name,'args':list(map(str,args)),'rc':p.returncode});assert p.returncode in allowed,(name,p.returncode,(p.stdout+p.stderr)[-1500:]);return p
assert all(shutil.disk_usage(p).free>40*1024**3 for p in ['/mnt/c','/mnt/v','/tmp'])
inputs={}
for name in ['bank.c','tables.h','capture.S','original-candidate.S','slow-islands.S']:
 p=O/name;blob=subprocess.check_output(['git','-C',repo,'show',commit+':'+str(p.relative_to(R))]);assert hashlib.sha256(blob).hexdigest()==sha(p);inputs[name]=sha(p)
for name in ['capture.S','original-candidate.S','slow-islands.S','bank.c']:
 obj=T/(name+'.o');cmd=['aarch64-linux-gnu-gcc','-O2','-Wall','-Wextra','-march=armv8.5-a+rcpc','-fno-pie','-I'+str(O),'-c',O/name,'-o',obj]
 start=datetime.datetime.now(datetime.timezone.utc).isoformat();run('compile-'+name.replace('.','-'),cmd)
 assert all(sha(O/n)==h for n,h in inputs.items())
 receipts.append({'source':str((O/name).relative_to(R)),'source_commit':commit,'source_sha256':inputs[name],'blob_sha256':inputs[name],'headers':{'tables.h':inputs['tables.h']} if name=='bank.c' else {},'command':list(map(str,cmd)),'start_utc':start,'end_utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),'object_sha256':sha(obj),'object':str(obj),'source_unchanged_after':True})
cmd=['aarch64-linux-gnu-gcc','-static','-no-pie',*[T/(n+'.o') for n in ['capture.S','original-candidate.S','slow-islands.S','bank.c']],'-o',T/'bank'];run('link',cmd)
run('symbols',['aarch64-linux-gnu-nm','-n',T/'bank'])
names={x['label'] for v in json.loads((O/'generation.json').read_text())['variants'] for x in v['ops']}
addrs=[int(l.split()[0],16) for l in (O/'symbols.log').read_text().splitlines() if len(l.split())==3 and l.split()[2] in names]
run('objdump',['aarch64-linux-gnu-objdump','-d','--start-address='+str(min(addrs)),'--stop-address='+str(max(addrs)+4),T/'bank'])
run('capture-disassembly',['aarch64-linux-gnu-objdump','-d','--disassemble=bank_call',T/'bank'])
for n in ['original-candidate.S','slow-islands.S']:run('relocations-'+n,['aarch64-linux-gnu-readelf','-rW',T/(n+'.o')])
p=run('functional',['qemu-aarch64-static','-cpu','max',T/'bank'],timeout=180)
functional=json.loads(p.stdout);assert functional['status']=='PASS_QEMU_FUNCTIONAL_ONLY'
(O/'functional.json').write_text(json.dumps(functional,indent=2)+'\n')
shutil.copy2(T/'bank',O/'bank-aarch64-linux.elf')
(O/'compilation.json').write_text(json.dumps({'task':'T1881','source_commit':commit,'inputs':inputs,'receipts':receipts,'link_command':list(map(str,cmd)),'linked_objects':{str(T/(n+'.o')):sha(T/(n+'.o')) for n in ['capture.S','original-candidate.S','slow-islands.S','bank.c']},'elf_sha256':sha(T/'bank'),'compiler':run('compiler-version',['aarch64-linux-gnu-gcc','--version']).stdout,'qemu':run('qemu-version',['qemu-aarch64-static','--version']).stdout,'runs':runs},indent=2)+'\n')
print(json.dumps({k:v for k,v in functional.items() if k!='fault_witnesses'}))
