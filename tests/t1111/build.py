"""Build probe-only archives/ELFs. Official NRO composition belongs to E2."""
from pathlib import Path
import argparse,subprocess,json,hashlib,shutil,os
R=Path(__file__).resolve().parents[2]
p=argparse.ArgumentParser();p.add_argument('--output',required=True);p.add_argument('--switch-only',action='store_true');a=p.parse_args();O=Path(a.output).resolve()
assert shutil.disk_usage('/mnt/c').free>=20_000_000_000
assert (O/'data-manifest.json').exists();B=O/'objects';B.mkdir(exist_ok=False)
source_id=hashlib.sha256(b''.join(p.read_bytes() for p in sorted((R/'tests/t1111').glob('*')) if p.is_file())).hexdigest()
commands=[]
def run(cmd):
 commands.append(cmd)
 with (O/'build.log').open('a') as f:subprocess.run(cmd,check=True,stdout=f,stderr=subprocess.STDOUT,env=dict(os.environ,DEVKITPRO="/opt/devkitpro"))
for platform in (['switch'] if a.switch_only else ['linux','switch']):
 D=B/platform;D.mkdir();dk='/opt/devkitpro/devkitA64/bin/aarch64-none-elf-'
 cc=[dk+'g++'] if platform=='switch' else ['/usr/lib/llvm-19/bin/clang++','--target=aarch64-linux-gnu','--gcc-toolchain=/usr','-nostdinc++','-nostdlib++']
 arch=['-mcpu=cortex-a78c+crypto','-mtp=soft','-fPIE','-D__SWITCH__','-D__SWITCH2__','-isystem','/opt/devkitpro/libounce/include'] if platform=='switch' else []
 flags=arch+['-O3','-g','-std=gnu++17','-fno-exceptions','-fno-rtti','-Wall','-Wextra','-Werror','-Wno-unused-label','-Wno-unused-but-set-variable','-I'+str(O),'-I'+str(R/'tests/t1111'),'-DT1111_SOURCE_ID="'+source_id+'"']
 objects=[]
 for variant in ['v','f']:
  defs=['-Dcpp_core=t1111_'+variant+'_cpp_core']
  if variant=='v':defs+=['-DT1087_COVERAGE','-Dcoverage=t1111_v_coverage','-Dcheck_read=t1111_check_read','-Dcheck_write=t1111_check_write','-Dtrace_cpp_write=t1111_trace_cpp_write']
  obj=D/(variant+'_core.o');run(cc+flags+defs+['-c',str(O/'core.cpp'),'-o',str(obj)]);objects.append(obj)
  for name in ['replay','adapter']:
   obj=D/(variant+'_'+name+'.o');run(cc+arch+['-c',str(O/(variant+'_'+name+'.s')),'-o',str(obj)]);objects.append(obj)
 for name in ['probe','main']:
  obj=D/(name+'.o');run(cc+flags+['-c',str(R/'tests/t1111'/(name+'.cpp')),'-o',str(obj)])
  if name=='probe':objects.append(obj)
 archive=D/'libt1111_probe.a';run([dk+'ar' if platform=='switch' else 'aarch64-linux-gnu-ar','rcs',str(archive)]+[str(x) for x in objects])
 link=cc+arch+(['-specs=/opt/devkitpro/libounce/switch.specs','-L/opt/devkitpro/libounce/lib','-lnx'] if platform=='switch' else ['-static'])
 # Put libraries after objects for the standalone libounce link.
 libs=link[-2:] if platform=='switch' else []
 if libs:link=link[:-2]
 run(link+[str(D/'main.o'),str(archive),'-Wl,-Map='+str(D/'probe.map')]+libs+['-o',str(D/'t1111-probe.elf')])
manifest=dict(environment={'DEVKITPRO':'/opt/devkitpro'},source_inputs={str(p.relative_to(R)):hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted((R/'tests/t1111').glob('*')) if p.is_file()},source_id=source_id,parent='48a27eb8',commands=commands,official_nro='E2 only, from integration/me1',artifacts={str(p.relative_to(O)):hashlib.sha256(p.read_bytes()).hexdigest() for p in B.rglob('*') if p.is_file()})
(O/'build.json').write_text(json.dumps(manifest,indent=2));print('BUILD_PASS',source_id,flush=True)
