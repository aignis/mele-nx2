from pathlib import Path
import json,subprocess,hashlib,sys,importlib.util,shutil
r=Path('/mnt/v/masseffect/me1-sw2');o=r/'out/t1923-profiler133';o.mkdir(exist_ok=True);t=Path('/tmp/me1-build/t1923-compile');t.mkdir(parents=True,exist_ok=True);commit=sys.argv[1];repo=str(r)
src=t/'switch_capture.c';src.write_bytes(subprocess.check_output(['git','-C',repo,'show',commit+':scripts/t1923/sources/switch_capture.c']))
old=json.loads((r/'out/t1917-profiler133/switch_capture-compile-receipt.json').read_text());headers=[(h['git_path'],h['local_path']) for h in old['headers']]
command=old['command'][:];command=[str(src) if x==old['sources'][0]['local_path'] else x for x in command];obj=t/'switch_capture.c.o';dep=t/'switch_capture.d';command[command.index('-o')+1]=str(obj);command[command.index('-MF')+1]=str(dep);command+=['-DPF_DELAY_SECONDS=0','-DPF_DURATION_SECONDS=45']
spec=importlib.util.spec_from_file_location('wrapper','/tmp/me1-build/t1917-profiler-c/compile_with_receipt.py');wrapper=importlib.util.module_from_spec(spec);spec.loader.exec_module(wrapper)
receipt,rc,stdout,stderr=wrapper.compile_with_receipt(object_path=str(obj),receipt_path=str(o/'switch_capture-compile-receipt.json'),command=command,source_repo=repo,source_commit=commit,sources=[('scripts/t1923/sources/switch_capture.c',str(src))],headers=headers,depfile=str(dep),depfile_repo_root='/not-used-explicit-frozen-headers',object_name='switch_capture.c.o')
(o/'switch_capture-compile.log').write_text(stdout+stderr);assert rc==0,stderr
for h in receipt['sources']+receipt['headers']:assert h['git_blob_sha256']==h['sha256_before']==h['sha256_after'],h
shutil.copyfile(obj,o/'switch_capture.c.o')
for n in ['profiler.c.o','profiler-compile-receipt.json']:shutil.copyfile(r/'out/t1917-profiler133'/n,o/n)
archive=o/'libguest_profiler_switch.a';shutil.copyfile(r/'out/t1917-profiler133/libguest_profiler_switch.a',archive);subprocess.run(['/opt/devkitpro/devkitA64/bin/aarch64-none-elf-ar','rD',str(archive),str(obj)],check=True)
print('object',hashlib.sha256(obj.read_bytes()).hexdigest());print('archive',hashlib.sha256(archive.read_bytes()).hexdigest())
