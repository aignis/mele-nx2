import json,hashlib,subprocess,shutil,sys,importlib.util
from pathlib import Path
ROOT=Path('/mnt/v/masseffect/me1-sw2');OUT=ROOT/'out/t1917-profiler133';TMP=Path('/tmp/me1-build/t1917-profiler-c');REPO='/mnt/v/masseffect/me1-sw2';commit=sys.argv[1]
TMP.mkdir(parents=True,exist_ok=True)
def blob(p):return subprocess.check_output(['git','-C',REPO,'show',commit+':scripts/t1917/'+p])
for p in ['compile_with_receipt.py','dependencies.json']:(TMP/p).write_bytes(blob(p))
meta=json.loads((TMP/'dependencies.json').read_text());headers=[]
for h in meta:
 original=h['original'];dst=TMP/'frozen'/original.lstrip('/');dst.parent.mkdir(parents=True,exist_ok=True);data=blob(h['git_path'].removeprefix('scripts/t1917/'));assert hashlib.sha256(data).hexdigest()==h['sha256'];dst.write_bytes(data);headers.append((h['git_path'],str(dst)))
for p in ['profiler.c','profiler.h','switch_capture.c','capture.h','driver_profile.h']:(TMP/p).write_bytes(blob('sources/'+p))
# Local profiler headers override old compile dependency versions.
headers += [('scripts/t1917/sources/'+p,str(TMP/p)) for p in ['profiler.h','capture.h','driver_profile.h']]
spec=importlib.util.spec_from_file_location('wrapper',TMP/'compile_with_receipt.py');wrapper=importlib.util.module_from_spec(spec);spec.loader.exec_module(wrapper)
old=json.loads((ROOT/'out/128c-crash-ab/B/switch_capture-compile-receipt.json').read_text());args=old['command'][:old['command'].index('-MD')];cmd=[];issystem=False
for i,arg in enumerate(args):
 if i==0:cmd.append(arg);continue
 if arg.startswith('-I'):
  cmd.append('-I'+str(TMP) if arg=='-I/tmp/me1-build/t1681-ab/B' else '-I'+str(TMP/'frozen'/arg[2:].lstrip('/')))
 elif issystem:cmd.append(str(TMP/'frozen'/arg.lstrip('/')));issystem=False
 else:cmd.append(arg);issystem=arg=='-isystem'
# Explicit base timing configuration: defaults are 30 s/30 s, matching original base build.
for name,member in [('profiler','profiler.c.o'),('switch_capture','switch_capture.c.o')]:
 dep=TMP/(name+'.d');obj=TMP/member;command=cmd+['-MD','-MF',str(dep),'-c',str(TMP/(name+'.c')),'-o',str(obj)]
 receipt,rc,stdout,stderr=wrapper.compile_with_receipt(object_path=str(obj),receipt_path=str(OUT/(name+'-compile-receipt.json')),command=command,source_repo=REPO,source_commit=commit,sources=[('scripts/t1917/sources/'+name+'.c',str(TMP/(name+'.c')))],headers=headers,depfile=str(dep),depfile_repo_root='/not-used-explicit-frozen-headers',object_name=member)
 (OUT/(name+'-compile.log')).write_text(stdout+stderr);assert rc==0,(name,stderr)
 for h in receipt['sources']+receipt['headers']:assert h['git_blob_sha256']==h['sha256_before']==h['sha256_after'],h
 known={str(Path(h['local_path']).resolve()) for h in receipt['headers']};assert all(str(Path(p).resolve()) in known for p in receipt['depfile']['headers_discovered']), 'unfrozen dependency'
 shutil.copyfile(obj,OUT/member);print(name,receipt['object']['sha256'])
base=ROOT/'out/128b-driver-profile/libguest_profiler_switch.a';archive=OUT/'libguest_profiler_switch.a';shutil.copyfile(base,archive);subprocess.run(['/opt/devkitpro/devkitA64/bin/aarch64-none-elf-ar','rD',str(archive),str(TMP/'profiler.c.o'),str(TMP/'switch_capture.c.o')],check=True)
print('archive',hashlib.sha256(archive.read_bytes()).hexdigest())
