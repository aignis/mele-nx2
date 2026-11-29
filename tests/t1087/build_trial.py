from pathlib import Path
import subprocess,json,hashlib,shutil
R=Path(__file__).resolve().parents[2];O=R/'out/trial';O.mkdir(exist_ok=False)
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
assert shutil.disk_usage('/mnt/c').free>20_000_000_000
src=Path('/home/icasula/me1-permanent/switch-two-core-corpus/b1/sources/code_125.s')
s=src.read_text();label='L_fn_0x604f60_loc_0x605120:';assert s.count(label)==1
# Only external fallthrough selects C++. The original core remains as reference.
s=s.replace(label,'stp x16,x30,[sp,#-16]!\nbl t1087_cpp_guest_entry\nldp x16,x30,[sp],#16\nb L_fn_0x604f60_loc_0x6053af\n'+label)
(O/'code_125.s').write_text(s)
subprocess.run(['aarch64-linux-gnu-as','-march=armv8.4-a',str(O/'code_125.s'),'-o',str(O/'code_125.o')],check=True)
common=['/usr/lib/llvm-19/bin/clang++','--target=aarch64-linux-gnu','--gcc-toolchain=/usr','-nostdinc++','-fno-exceptions','-fno-rtti','-O3','-I'+str(R/'out/replay')]
subprocess.run(common+['-c',str(R/'out/replay/core.cpp'),'-o',str(O/'core.o')],check=True)
subprocess.run(['aarch64-linux-gnu-as','-march=armv8.4-a',str(R/'out/replay/adapter.s'),'-o',str(O/'adapter.o')],check=True)
c=json.loads(Path('/mnt/v/masseffect/me1-sw2/out/t976/build.json').read_text());old='/home/icasula/me1-permanent/switch-two-core-corpus/b1/objects/code_125.o';assert c['link'].count(old)==1
link=[str(O/'code_125.o') if x==old else str(O/'lift-host-t1087-cpp') if x.endswith('/lift-host-t976') else '-Wl,-Map='+str(O/'link.map') if x.startswith('-Wl,-Map=') else x for x in c['link']]
link[1:1]=[str(O/'adapter.o'),str(O/'core.o')]
with (O/'link.log').open('w') as f:subprocess.run(link,check=True,stdout=f,stderr=subprocess.STDOUT)
(O/'build.json').write_text(json.dumps(dict(binary_sha256=sha(O/'lift-host-t1087-cpp'),control_sha256=c['binary_sha256'],link=link,source_sha256=sha(src),selector='compile-time, frozen before guest, independent of instrumentation and sampling',verification=False,diagnostic=False,other_optimizations=False),indent=2))
# Build the exact same C++ and ABI adapter with the destination Switch toolchain.
S=O/'switch';S.mkdir();dk='/opt/devkitpro/devkitA64/bin/aarch64-none-elf-'
subprocess.run([dk+'g++','-O3','-std=c++17','-march=armv8-a+crc+crypto','-mtune=cortex-a57','-fPIC','-ffunction-sections','-fdata-sections','-fno-exceptions','-fno-rtti','-I'+str(R/'out/replay'),'-c',str(R/'out/replay/core.cpp'),'-o',str(S/'core.o')],check=True)
for name,srcfile in [('adapter',R/'out/replay/adapter.s'),('code_125',O/'code_125.s')]:subprocess.run([dk+'as','-march=armv8.4-a',str(srcfile),'-o',str(S/(name+'.o'))],check=True)
subprocess.run([dk+'ar','rcs',str(S/'libt1087_cpp.a'),str(S/'adapter.o'),str(S/'core.o')],check=True)
print('TRIAL_AND_SWITCH_PASS',sha(O/'lift-host-t1087-cpp'),flush=True)
