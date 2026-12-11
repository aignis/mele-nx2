from pathlib import Path
import subprocess,shlex,json,hashlib,time,shutil,concurrent.futures,os,re
R=Path('/home/icasula/e3-ouncevk');H=Path('/home/icasula/e2-ouncevk-va-reserve-06d7dbd');OLD=H/'src';B=OLD/'build/native-headless';T=Path('/tmp/me1-build/t2602');N=T/'build';O=Path('/mnt/v/masseffect/me1-sw2/out/t2602');O.mkdir(parents=True,exist_ok=True)
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def git(*a):return subprocess.check_output(['git','-C',str(R),*a])
commit=git('rev-parse','HEAD').decode().strip();assert commit=='68c926c2a31b6cf05e7c10df814d878ef84247cf';assert not git('status','--porcelain')
shutil.copytree(B,N,symlinks=True,dirs_exist_ok=True)
start=time.time();recipe=(H/'scripts/package-vulkan.sh').read_text();archives=re.search('DRIVER_ARCHIVES="(.*?)"',recipe,re.S)[1].split();targets=['src/nouveau/vulkan/libnvk.a']+archives
commands=subprocess.check_output(['ninja','-C',str(B),'-t','commands',*targets],text=True).splitlines()
def transform(cmd):
 # Generated paths stay relative to isolated build. Tracked sources resolve to published checkout.
 parts=shlex.split(cmd);out=[]
 for a in parts:
  a=a.replace(str(B),str(N))
  if '../../' in a:
   # Sources and subproject includes may be prefixed with -I or rust options.
   idx=a.find('../../');tail=a[idx+6:];p=R/tail
   if not p.exists():p=OLD/tail
   a=a[:idx]+str(p)
  out.append(a)
 return out
comp=[];ars=[];rust=[]
for cmd in commands:
 if cmd.startswith('rm -f ') and 'gcc-ar csrDT ' in cmd:
  ars.append(transform(cmd.split(' && ',1)[1]));continue
 args=shlex.split(cmd)
 if not args:continue
 if args[0].endswith(('aarch64-none-elf-gcc','aarch64-none-elf-g++')) and '-c' in args:comp.append(transform(cmd))
 elif 'rustc-wrapper.sh' in args[0] and '--crate-type' in args:
  typ=args[args.index('--crate-type')+1]
  if typ=='staticlib':rust.append(transform(cmd))
# Preserve the four completed comparisons; reuse the candidate objects only when the compile recipe matches.
completed=json.loads(Path('/mnt/v/masseffect/me1-sw2/out/t2579/compile.json').read_text());reuse={Path(x['source']).name:x for x in completed if x['mode']=='candidate'}
records=[]
def run(args):
 output=args[args.index('-o')+1] if '-o' in args else None
 src=args[args.index('-c')+1] if '-c' in args else None
 rec={'command':args,'source':src};dest=N/output if output else None
 if src and Path(src).name in reuse:
  x=reuse[Path(src).name];old=Path('/mnt/v/masseffect/me1-sw2/out/t2579')/('candidate-'+Path(src).name+'.o');assert sha(old)==x['object_sha256'];dest.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(old,dest);rec['reused_receipt']='out/t2579/compile.json';rec['object_sha256']=sha(dest);return rec
 if src:
  p=Path(src) if Path(src).is_absolute() else N/src
  rec['source_sha256']=sha(p)
  if p.is_relative_to(R):
   blob=git('show',commit+':'+str(p.relative_to(R)));rec['blob_sha256']=hashlib.sha256(blob).hexdigest();assert rec['source_sha256']==rec['blob_sha256']
 p=subprocess.run(args,cwd=N,stdout=subprocess.PIPE,stderr=subprocess.STDOUT)
 rec['returncode']=p.returncode
 if p.returncode:
  (O/'failure.log').write_bytes(p.stdout);raise RuntimeError('command failed: '+shlex.join(args)[:300])
 if dest:rec['object_sha256']=sha(dest)
 return rec
print('compile tasks',len(comp),'rust static',len(rust),'archives',len(ars),flush=True)
with concurrent.futures.ThreadPoolExecutor(max_workers=6) as pool:
 for i,rec in enumerate(pool.map(run,comp)):
  records.append(rec)
  if i%100==0:print('compiled',i,flush=True)
for args in ars:run(args)
for args in rust:records.append(run(args))
(O/'build.json').write_text(json.dumps({'commit':commit,'start_epoch':start,'seconds':time.time()-start,'records':records,'inherited_generated_and_rust':{str(x.relative_to(N)):sha(x) for x in N.rglob('*') if x.is_file() and x.suffix in ['.rlib','.so','.rs']},'note':'generated headers and Rust dependencies preserved by hash from historical T1359 environment; not full provenance PASS'},indent=2)+'\n')
# Package with exact historical prelink/localization, changing only isolated input/output paths.
script=recipe.replace('VULKAN_BUILD="$SRC/build/native-headless"','VULKAN_BUILD="'+str(N)+'"');pack=T/'package.sh';pack.write_text(script)
env=dict(os.environ,SRC=str(R),TMPDIR=str(T));subprocess.run(['sh',str(pack),str(O/'driver')],env=env,check=True)
print('LIBRARY',sha(O/'driver/lib/libouncevk.a'),'seconds',time.time()-start,flush=True)

