"""Actual effective Blackbox/command wrappers with CPU Vulkan service doubles."""
from pathlib import Path
import subprocess,sys,json,shutil,hashlib,resource,signal,importlib.util,time
S=Path(sys.argv[1]);W=Path('/tmp/me1-build/t1743-blackbox-tests');D=W/'source';O=Path('/mnt/v/masseffect/me1-sw2/out/night-20261201/renderer-lab/blackbox/tests');O.mkdir(parents=True,exist_ok=True)
subprocess.run(['python3',str(S/'scripts/t1743_blackbox/prepare_tests.py'),str(S),str(D)],check=True)
vk='/home/icasula/e3-t5-f952-20261123/upstream/externals/vulkan-headers/include';common=['-std=c++23','-O1','-g','-pthread','-I'+str(D),'-I'+vk,'-DVULKAN_HPP_NO_STRUCT_CONSTRUCTORS'];cross=['--target=aarch64-linux-gnu','--gcc-toolchain=/usr','-static','-nostdinc++','-isystem','/tmp/me1-build/t1756-cross/root/usr/aarch64-linux-gnu/include/c++/13','-isystem','/tmp/me1-build/t1756-cross/root/usr/aarch64-linux-gnu/include/c++/13/aarch64-linux-gnu','-L/tmp/me1-build/t1756-cross/root/usr/lib/gcc-cross/aarch64-linux-gnu/13'];results=[]
def run(cmd,name,expected=0,timeout=60):
 p=subprocess.run(cmd,capture_output=True,timeout=timeout,preexec_fn=lambda:resource.setrlimit(resource.RLIMIT_CORE,(0,0)));(O/(name+'.log')).write_bytes(p.stdout+p.stderr)
 assert p.returncode==expected,(name,p.returncode,p.stderr[-2000:]);return p
for kind,compiler,flags,prefix in [('host','g++',[],[]),('asan-ubsan','g++',['-fsanitize=address,undefined','-fno-omit-frame-pointer'],[]),('qemu','clang++-19',cross,['qemu-aarch64-static'])]:
 for name in ('forwarding','stress'):
  exe=W/(name+'-'+kind);cmd=[compiler,*common,*flags,str(D/(name+'.cpp')),'-o',str(exe)];run(cmd,name+'-'+kind+'-build');p=run([*prefix,str(exe)],name+'-'+kind);results.append(dict(test=name,kind=kind,status='PASS',stdout=p.stdout.decode(),command=cmd));print('PASS',name,kind,flush=True)
# TSan exercises shared request state, registry and bounded publication.
exe=W/'stress-tsan';cmd=['g++',*common,'-fsanitize=thread',str(D/'stress.cpp'),'-o',str(exe)];run(cmd,'tsan-build');p=subprocess.run([str(exe)],capture_output=True);(O/'tsan.log').write_bytes(p.stdout+p.stderr)
if b'unexpected memory mapping' in p.stderr:results.append(dict(test='stress',kind='tsan',status='ENVIRONMENT_BLOCKED',returncode=p.returncode))
else:assert p.returncode==0,p.stderr[-2000:];results.append(dict(test='stress',kind='tsan',status='PASS'))
# Mutants must fail actual wrapper forwarding and registry restoration assertions.
for name,filename,before,after in [('drop-vulkan','commands116.h','cb.fillBuffer(d,offset,size,value);',''),('drop-registry','blackbox116.h','inline void Create(uint64_t kind,uint64_t h,uint64_t size=0,uint64_t address=0,uint64_t parent=0,uint64_t offset=0,uint64_t extent=0) {','inline void Create(uint64_t kind,uint64_t h,uint64_t size=0,uint64_t address=0,uint64_t parent=0,uint64_t offset=0,uint64_t extent=0) { if(!RendererLabBlackbox::Recording())return;')]:
 original=(D/filename).read_bytes();assert before.encode() in original;(D/filename).write_bytes(original.replace(before.encode(),after.encode()));exe=W/name
 try:
  run(['g++',*common,str(D/('stress.cpp' if name=='drop-registry' else 'forwarding.cpp')),'-o',str(exe)],name+'-build');p=subprocess.run([str(exe)],capture_output=True,preexec_fn=lambda:resource.setrlimit(resource.RLIMIT_CORE,(0,0)));(O/(name+'.log')).write_bytes(p.stdout+p.stderr);assert p.returncode!=0,'mutant survived';results.append(dict(test=name,status='KILLED',returncode=p.returncode))
 finally:(D/filename).write_bytes(original)
# Reuse original fatal suite's complete assertions/parser, with the effective
# unmodified abort-chain source and original allocation interceptor body.
spec=importlib.util.spec_from_file_location('reader',D/'read_blackbox.py');m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);read=m.read;read_session=m.read_session
original=(S/'scripts/t1743/tests/suite/run.py').read_text();checks=original[original.index(" for mode in ['normal'"):original.index(' # Record truncation boundaries')];checks='\n'.join(line[1:] if line.startswith(' ') else line for line in checks.splitlines())
functional_results=results.copy();fatal_results=[];fatal_output=W/('fatal-output-'+str(time.time_ns()));fatal_output.mkdir()
for architecture,compiler,flags,prefix in [('host','g++',[],[]),('qemu','clang++-19',cross,['qemu-aarch64-static'])]:
 runtime_object=W/('runtime-'+architecture+'.o');cc='gcc' if architecture=='host' else 'clang-19';cflags=[] if architecture=='host' else ['--target=aarch64-linux-gnu','--gcc-toolchain=/usr'];run([cc,*cflags,'-D__SWITCH__','-ffunction-sections','-fdata-sections','-I'+str(D),'-c',str(D/'lift_log_paths.c'),'-o',str(runtime_object)],architecture+'-runtime-build')
 for quiet in (0,1):
  arch=architecture+'-capture-disabled-'+str(quiet);binary=W/('fatal-'+arch);out=fatal_output;results=fatal_results
  cmd=[compiler,*common,*flags,'-DTEST_CAPTURE_DISABLED='+str(quiet),'-ffunction-sections','-fdata-sections',str(D/'fatal_test.cpp'),str(D/'exit_fixture.cpp'),str(D/'exit_hooks.cpp'),str(runtime_object),'-Wl,--gc-sections,--wrap=abort,--wrap=_Z16assert_fail_implv,--wrap=_Z16unreachable_implv,--wrap=__assert_func','-o',str(binary)];run(cmd,arch+'-build');exec(checks);print('PASS fatal',arch,flush=True)
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
report=dict(status='PASS',effective_allocate_trace=json.loads((D/'effective-body-proof.json').read_text()),functional=functional_results,fatal=fatal_results,source_hashes={p.name:sha(p) for p in D.iterdir() if p.is_file()},limits=['Actual Blackbox, VA/guard code, wrapped command functions, allocation-interceptor body and effective exit hooks; Vulkan calls use CPU argument-checking doubles','Idle-boundary helper tested with live modeled handles and concurrent writers; physical game/Vulkan transitions not proved','No physical speedup or global savings measured'])
import tarfile
with tarfile.open(O/'fatal-evidence.tar.gz','w:gz') as tar:tar.add(fatal_output,arcname='fatal-output')
report['fatal_evidence_sha256']=sha(O/'fatal-evidence.tar.gz')
(O/'results.json').write_text(json.dumps(report,indent=2));print('PASS fatal cases',len(fatal_results),flush=True)
