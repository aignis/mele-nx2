"""Native observer unit tests plus the independent host shader/abort regression."""
from pathlib import Path
import hashlib,json,os,subprocess,sys
ROOT=Path(__file__).resolve().parents[2];OUT=Path(sys.argv[1]).resolve();OUT.mkdir(parents=True,exist_ok=False)
SRC=ROOT/'renderer/switch_videocore/slm';TEST=ROOT/'tests/t1149'
rows=[]
def run(args,**kwargs):
 r=subprocess.run(list(map(str,args)),capture_output=True,text=True,check=True,**kwargs)
 rows.append(dict(command=list(map(str,args)),stdout=r.stdout,stderr=r.stderr));return r
run(['g++','-std=c++17','-O1','-g','-fsanitize=address,undefined','-I'+str(SRC),TEST/'hooks.cpp',SRC/'hooks.cpp','-o',OUT/'hooks'])
for case in ['budget','account','failure','packet','badqmd','badaddress','unmapped','success','gpuaccount','gpubudget','freed_mapping']:
 run([OUT/'hooks',case],timeout=15)
wrap=['malloc','calloc','realloc','aligned_alloc','free','nvIoctl3']
run(['g++','-std=c++17','-O2','-I'+str(SRC),TEST/'wrappers.cpp',SRC/'hooks.cpp',SRC/'wrappers.cpp',*['-Wl,--wrap='+w for w in wrap],'-o',OUT/'wrappers'])
for case in ['budget','alloc']:run([OUT/'wrappers',case],timeout=15)
for i in range(5):run([OUT/'wrappers','bench'],timeout=15)
run(['cc','-std=c11','-O2','-ffunction-sections','-fdata-sections','-D__SWITCH__','-DME1_T1149_SLM_PROBE=1','-I'+str(ROOT/'runtime/switch/source'),'-c',ROOT/'runtime/switch/source/ouncevk_channel_tap.c','-o',OUT/'tap.o'])
run(['g++','-std=c++17','-O2','-ffunction-sections','-fdata-sections','-I'+str(SRC),TEST/'tap.cpp',SRC/'hooks.cpp',SRC/'wrappers.cpp',OUT/'tap.o','-Wl,--gc-sections,--wrap=nvIoctl,--wrap=nvIoctl2','-o',OUT/'tap'])
run([OUT/'tap'],timeout=15)
# Compile-time warnings are evidence too; native code is not executed with a host device layout.
run(['g++','-std=c++17','-O2','-Wall','-Wextra','-Wno-missing-field-initializers','-Wno-misleading-indentation','-c',SRC/'native.cpp','-o',OUT/'native-host.o'])
env=dict(os.environ,T1147_TOOLS='/home/icasula/e3-t1147/out/tools/root/usr/bin')
run(['python3',ROOT/'tests/t1147/run.py',OUT/'semantics'],env=env,timeout=60)
# Disabling the probe conditional must reproduce the exact original channel diagnostic source.
tap=ROOT/'runtime/switch/source/ouncevk_channel_tap.c';lines=tap.read_text().splitlines(True);out=[];skip=False
for line in lines:
 if line.strip()=='#ifdef ME1_T1149_SLM_PROBE':assert not skip;skip=True;continue
 if skip and line.strip()=='#endif':skip=False;continue
 if not skip:out.append(line)
base=Path('/home/icasula/e2-t1144-dispatch-journal/runtime/switch/source/ouncevk_channel_tap.c')
assert ''.join(out)==base.read_text()
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
result=dict(task='T1149 (calentamiento de memoria privada)',status='PASS host only; native physical probe pending',
 tests=rows,coverage=dict(sanitized_hooks=11,wrapped_allocators=2,actual_tap_veto=1,host_shader_and_fail_stop=12,host_overhead_trials=5,
  gpu_sync_changes=0,driver_binary_changes=0,native_physical=False),
 source_files={str(p.relative_to(ROOT)):sha(p) for folder in [SRC,TEST] for p in folder.iterdir() if p.is_file()},
 tap_source_sha256=sha(tap),base_tap_sha256=sha(base))
(OUT/'result.json').write_text(json.dumps(result,indent=2)+'\n')
print('PASS 11 sanitized observer cases, 2 wrapped allocator cases, actual tap veto, 12 shader/fail-stop cases; physical SLM pending')
