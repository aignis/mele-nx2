from pathlib import Path
import hashlib,json,subprocess,shutil,datetime,struct,time
R=Path('/mnt/v/masseffect/me1-sw2');O=R/'out/night-20261201/arm64-dead-nzcv-bank';T=Path('/tmp/me1-build/t1860');T.mkdir(exist_ok=True,parents=True)
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def put(n,x):(O/n).write_text(json.dumps(x,indent=2)+'\n')
r=json.loads((O.parent/'arm64-dead-nzcv-recipe.json').read_text());source=Path(r['off_reproduction']['input']);obj=Path(r['evidence']['object']['path'])
assert sha(source)==r['off_reproduction']['input_sha256'];assert sha(obj)==r['evidence']['object']['sha256']
free={p:shutil.disk_usage(p).free for p in ['/mnt/c','/mnt/v','/tmp']};assert min(free.values())>40*1024**3
assert sha('/usr/bin/clang-19')==r['off_reproduction']['compiler']['sha256']
shutil.copyfile(source,O/'code_125-frozen.s');start=datetime.datetime.now(datetime.timezone.utc).isoformat();cmd=r['off_reproduction']['argv_template'][:-1]+[str(T/'code_125-off.o')]
p=subprocess.run(cmd,capture_output=True,text=True);(O/'off-build.log').write_text(p.stdout+p.stderr);assert p.returncode==0
ns={};exec((R/'out/139-no-stack-dmb/startup-dossier-t1750.py').read_text().split("base=R/'133-savedata")[0],ns)
a,ss,sy,_=ns['read'](obj);b,ts,ty,_=ns['read'](T/'code_125-off.o')
allocated=[];nonalloc=[]
for n,s in ss.items():
 t=ts[n];same=s==t and (s[1]==8 or a[s[4]:s[4]+s[5]]==b[t[4]:t[4]+t[5]])
 if s[2]&2:assert same,n;allocated.append(n)
 elif not same:nonalloc.append(n)
assert sy==ty
rel=[n for n,s in ss.items() if s[1] in (4,9)]
for n in rel:
 s=ss[n];t=ts[n];assert a[s[4]:s[4]+s[5]]==b[t[4]:t[4]+t[5]],n
assert sha(source)==r['off_reproduction']['input_sha256']
res=dict(status='PASS',start=start,end=datetime.datetime.now(datetime.timezone.utc).isoformat(),command=cmd,source_sha256=sha(source),toolchain_sha256=sha('/usr/bin/clang-19'),original_sha256=sha(obj),off_sha256=sha(T/'code_125-off.o'),whole_file_equal=a==b,allocated_sections=allocated,symbols_equal=True,relocations_equal=rel,nonallocated_differences=nonalloc,free_bytes=free)
put('off-reproduction.json',res);print('OFF_PASS',res,flush=True)
