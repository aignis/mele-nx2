from pathlib import Path
import subprocess,shlex,json,hashlib,time,tarfile,io
R=Path('/home/icasula/e3-ouncevk'); OLD=Path('/home/icasula/e2-ouncevk-va-reserve-06d7dbd/src'); B=OLD/'build/native-headless'; T=Path('/tmp/me1-build/t2579'); O=Path('/mnt/v/masseffect/me1-sw2/out/t2579'); O.mkdir(parents=True,exist_ok=True)
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def git(*args):return subprocess.check_output(['git','-C',str(R),*args])
base=git('rev-parse','a904c24').decode().strip();head=git('rev-parse','HEAD').decode().strip()
bs=T/'base-src';bs.mkdir(exist_ok=True)
with tarfile.open(fileobj=io.BytesIO(git('archive',base))) as tf:tf.extractall(bs,filter='data')
cmds=json.loads((B/'compile_commands.json').read_text()); records=[]
for mode,root,commit in [('reference',bs,base),('candidate',R,head)]:
 for name in ['nvkmd_nvgpu_native_mem.c','nvkmd_nvgpu_native_host_mem.c']:
  e=next(x for x in cmds if x['file'].endswith('/'+name));args=shlex.split(e['command']);out=T/(mode+'-'+name+'.o'); dep=out.with_suffix('.d');new=[];i=0
  def remap(v):
   p=(B/v).resolve() if not Path(v).is_absolute() else Path(v)
   if p.is_relative_to(OLD) and not p.is_relative_to(OLD/'build'):return str(root/p.relative_to(OLD))
   return str(p)
  while i<len(args):
   a=args[i]
   if a in ['-o','-MF','-MQ']:
    new += [a,str(out if a!='-MF' else dep)];i+=2;continue
   if a.startswith('-I') and len(a)>2:a='-I'+remap(a[2:])
   elif a==e['file']:a=remap(a)
   new.append(a);i+=1
  source=root/(B/e['file']).resolve().relative_to(OLD)
  blob=git('show',commit+':'+str(source.relative_to(root))); assert sha(source)==hashlib.sha256(blob).hexdigest()
  start=time.time();p=subprocess.run(new,cwd=B,stdout=subprocess.PIPE,stderr=subprocess.STDOUT);(O/(mode+'-'+name+'.log')).write_bytes(p.stdout)
  rec={'mode':mode,'source':str(source.relative_to(root)),'commit':commit,'source_sha256':sha(source),'blob_sha256':hashlib.sha256(blob).hexdigest(),'command':new,'cwd':str(B),'returncode':p.returncode,'seconds':time.time()-start}
  if p.returncode:records.append(rec);(O/'compile.json').write_text(json.dumps(records,indent=2));raise SystemExit(p.stdout.decode()[-3000:])
  deps=shlex.split(dep.read_text().replace('\\\n',' '))[1:];ident=[]
  for f in deps:
   path=(Path(f) if Path(f).is_absolute() else B/f).resolve()
   if path.is_file():
    item={'path':str(path),'sha256':sha(path)}
    if path.is_relative_to(root):
     rel=str(path.relative_to(root));data=git('show',commit+':'+rel);item['blob_sha256']=hashlib.sha256(data).hexdigest();assert item['blob_sha256']==item['sha256']
    else:item['kind']='generated_or_toolchain_preserved_by_hash'
    ident.append(item)
  rec.update(dependencies=ident,object_sha256=sha(out));(O/out.name).write_bytes(out.read_bytes());records.append(rec);print(mode,name,'PASS',flush=True)
(O/'compile.json').write_text(json.dumps(records,indent=2)+'\n')
print('FOUR SWITCH COMPILES PASS')

