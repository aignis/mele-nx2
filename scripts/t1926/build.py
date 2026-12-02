"""Build isolated T1926 native IO fixture; never links corpus or historical84 lists."""
from pathlib import Path
import subprocess,json,hashlib,sys,importlib.util,shutil
R=Path('/mnt/v/masseffect/me1-sw2'); S=Path('/home/icasula/e2-t72-all-in-one'); C='885e92889c517e24e5069126df3cbdaa8ea9ae30'; P=sys.argv[1]
O=R/'out/t1926-thor133-input';O.mkdir(exist_ok=True,parents=True);T=Path('/tmp/me1-build/t1926');T.mkdir(exist_ok=True,parents=True)
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
def run(c):return subprocess.check_output(c,text=True,stderr=subprocess.STDOUT)
wrapper=T/'compile_with_receipt.py';wrapper.write_bytes(subprocess.check_output(['git','-C',str(R),'show',P+':scripts/t1917/compile_with_receipt.py']));spec=importlib.util.spec_from_file_location('receipt',wrapper);w=importlib.util.module_from_spec(spec);spec.loader.exec_module(w)
manifest={'task':'T1926','status':'ISOLATED_SOURCE_PROVIDER_PROOF','scope':{'corpus_linked':False,'boot133':False,'menu':False,'Normandy':False,'sampling':False,'renderer':False},'source_repo':str(S),'source_commit':C,'source_tree':run(['git','-C',str(S),'status','--porcelain']),'source_remote':run(['git','-C',str(S),'ls-remote','origin','refs/heads/e2/t72-all-in-one']),'harness_commit':P,'sources':[],'objects':[],'executables':{},'commands':[],'limitations':['Historical133 source-to-object receipt absent: object/source association uses equal retained object hashes and DWARF compilation-unit path, not a reproduced Switch compilation. Native receipts certify the newly compiled host objects only.','Host platform branches use POSIX pthreads, audio OFF and existing diagnostic defaults; does not certify full133 runtime ABI or physical controller.']}
base=json.loads((R/'out/night-20261201/T1921-Thor133/inputs133.json').read_text());provider=next(x for x in base if x['name']=='lift_hle_io.o')['baseline133'];assert sha(provider['path'])==provider['sha256'];old=S/'runtime/switch/build-72-all-in-one-ME1/lift_hle_io.o';assert sha(old)==provider['sha256'];manifest['baseline133_provider']=provider;manifest['retained_T72_object']={'path':str(old),'sha256':sha(old)}
(O/'baseline-dwarf.txt').write_text(run(['aarch64-linux-gnu-readelf','--debug-dump=info',provider['path']]).split('<1><2f>')[0]);manifest['T1921_manifest_sha256']=sha(R/'out/night-20261201/T1921-Thor133/manifest.json')
incs=['-I'+str(S/'runtime/switch/source')];flags=['aarch64-linux-gnu-gcc','-O2','-g','-pthread','-ffunction-sections','-fdata-sections',*incs]
units=[('io',S,C,'runtime/switch/source/lift_hle_io.c',None),('rumble',S,C,'runtime/switch/source/lift_rumble.c',None),('probe',R,P,'scripts/t1926/pad_probe.c',None),('absent',R,P,'scripts/t1926/pad_probe.c','-DABSENT_PROVIDER')]
for name,repo,commit,gpath,extra in units:
 src=T/(name+'.c') if repo==R else repo/gpath
 if repo==R:src.write_bytes(subprocess.check_output(['git','-C',str(R),'show',commit+':'+gpath]))
 dep=T/(name+'.d');obj=T/(name+'.o');cmd=flags+([extra] if extra else [])+['-MMD','-MF',str(dep),'-c',str(src),'-o',str(obj)]
 headers=[]
 if repo==R:headers=[('runtime/switch/source/lift_hle_io.h',str(S/'runtime/switch/source/lift_hle_io.h'))]
 # Probe includes a historical header; bind its repo separately below instead of attributing it to harness commit.
 if repo==R:headers=[]
 rec,rc,out,err=w.compile_with_receipt(object_path=str(obj),receipt_path=str(O/(name+'-receipt.json')),command=cmd,source_repo=str(repo),source_commit=commit,sources=[(gpath,str(src))],headers=headers,depfile=str(dep),depfile_repo_root=str(repo),object_name=name+'.o')
 (O/(name+'-build.log')).write_text(out+err);assert rc==0,err
 for h in rec['sources']+rec['headers']:assert h['sha256_before']==h['sha256_after']==h['git_blob_sha256'],h
 shutil.copyfile(obj,O/(name+'.o'));manifest['objects'].append({'path':str(O/(name+'.o')),'sha256':sha(obj),'receipt':name+'-receipt.json'});manifest['commands'].append(cmd)
 manifest['sources'].extend(rec['sources']+rec['headers'])
for name in ['lift_hle_io.h']:
 p=S/'runtime/switch/source'/name;b=subprocess.check_output(['git','-C',str(S),'show',C+':runtime/switch/source/'+name]);assert hashlib.sha256(b).hexdigest()==sha(p)
 manifest['probe_external_header']={'path':str(p),'sha256':sha(p),'repo':str(S),'commit':C}
for label,probe in [('input','probe'),('absent','absent')]:
 exe=O/('pad-'+label);cmd=['aarch64-linux-gnu-gcc','-static','-pthread','-Wl,-t','-Wl,-Map='+str(O/(label+'.map')),'-o',str(exe),str(T/(probe+'.o')),str(T/'io.o'),str(T/'rumble.o')];manifest['commands'].append(cmd);(O/(label+'-link.log')).write_text(run(cmd));manifest['executables'][label]={'path':str(exe),'sha256':sha(exe)}
 (O/(label+'-symbols.txt')).write_text(run(['aarch64-linux-gnu-nm',str(exe)]));(O/(label+'-elf.txt')).write_text(run(['aarch64-linux-gnu-readelf','-h','-l',str(exe)]))
manifest['link_inputs']=[]
for label in ['input','absent']:
 for line in (O/(label+'-link.log')).read_text().splitlines():
  path=Path(line.strip())
  if path.is_file():manifest['link_inputs'].append({'variant':label,'path':str(path),'sha256':sha(path)})
manifest['toolchain']=run(['aarch64-linux-gnu-gcc','--version']);manifest['disk']=run(['df','-h','/','/mnt/c','/mnt/v']);(O/'build-manifest.json').write_text(json.dumps(manifest,indent=2)+'\n');print('BUILD PASS isolated native provider fixtures')
