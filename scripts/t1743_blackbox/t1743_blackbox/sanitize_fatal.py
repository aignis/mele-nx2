"""Supplemental ASan/UBSan coverage of the real fatal/recovery state machine."""
from pathlib import Path
import subprocess,sys,resource,signal,json,importlib.util,time
S=Path(sys.argv[1]);W=Path('/tmp/me1-build/t1743-blackbox-tests');D=W/'source';O=Path('/mnt/v/masseffect/me1-sw2/out/night-20261201/renderer-lab/blackbox/tests');out=W/('fatal-sanitized-output-'+str(time.time_ns()));out.mkdir()
spec=importlib.util.spec_from_file_location('reader',D/'read_blackbox.py');m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);read=m.read;read_session=m.read_session
s=(S/'scripts/t1743/tests/suite/run.py').read_text();checks=s[s.index(" for mode in ['normal'"):s.index(' # Record truncation boundaries')];checks='\n'.join(line[1:] if line.startswith(' ') else line for line in checks.splitlines());results=[];prefix=[]
def compile(cmd,name):
 p=subprocess.run(cmd,capture_output=True,timeout=60);(O/(name+'.log')).write_bytes(p.stdout+p.stderr);assert p.returncode==0,p.stderr[-2000:]
rt=W/'runtime-asan.o';compile(['gcc','-D__SWITCH__','-fsanitize=address,undefined','-ffunction-sections','-fdata-sections','-I'+str(D),'-c',str(D/'lift_log_paths.c'),'-o',str(rt)],'fatal-asan-runtime-build')
for quiet in (0,1):
 arch='asan-ubsan-capture-disabled-'+str(quiet);binary=W/arch
 compile(['g++','-std=c++23','-O1','-g','-pthread','-fsanitize=address,undefined','-fno-omit-frame-pointer','-DTEST_CAPTURE_DISABLED='+str(quiet),'-I'+str(D),'-ffunction-sections','-fdata-sections',str(D/'fatal_test.cpp'),str(D/'exit_fixture.cpp'),str(D/'exit_hooks.cpp'),str(rt),'-Wl,--gc-sections,--wrap=abort,--wrap=_Z16assert_fail_implv,--wrap=_Z16unreachable_implv,--wrap=__assert_func','-o',str(binary)],arch+'-build');exec(checks);print('PASS',arch,flush=True)
import tarfile,hashlib
with tarfile.open(O/'fatal-sanitized-evidence.tar.gz','w:gz') as tar:tar.add(out,arcname=out.name)
(O/'fatal-sanitized.json').write_text(json.dumps(dict(status='PASS',cases=results,evidence='fatal-sanitized-evidence.tar.gz',evidence_sha256=hashlib.sha256((O/'fatal-sanitized-evidence.tar.gz').read_bytes()).hexdigest()),indent=2))
