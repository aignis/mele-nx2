from pathlib import Path
import subprocess,json,hashlib
R=Path('/mnt/v/masseffect/me1-sw2');O=R/'out/t3034';O.mkdir(exist_ok=True);T=Path('/tmp/me1-build/t3034');T.mkdir(parents=True,exist_ok=True);S=R/'out/t3030/source';sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
expected='54403c9511ee634879e92efc6a73b82d5a0d06165a4f6268e40cfd7c0bbe5c0f';assert sha(R/'out/t3030/T3030-gpu-scale.nro')==expected
root=Path('/home/icasula/e3-t235-arm-toolchain/root/usr');headers=root/'aarch64-linux-gnu/include/c++/13'
cmd=['clang++-19','--target=aarch64-linux-gnu','-std=c++20','-O2','-pthread','-nostdinc++','-isystem',str(headers),'-isystem',str(headers/'aarch64-linux-gnu'),'-isystem',str(headers/'backward'),'-c',str(S/'test_timestamp.cpp'),'-o',str(T/'test.o')]
link=['aarch64-linux-gnu-gcc','-static','-pthread',str(T/'test.o'),str(root/'lib/gcc-cross/aarch64-linux-gnu/13/libstdc++.a'),'-lm','-o',str(T/'test')]
for args,name in [(cmd,'compile.log'),(link,'link.log')]:
 result=subprocess.run(args,capture_output=True,text=True);(O/name).write_text(result.stdout+result.stderr);assert result.returncode==0,result.stderr
run=['qemu-aarch64-static','-cpu','max',str(T/'test')];p=subprocess.run(run,capture_output=True,text=True);(O/'qemu.log').write_text(p.stdout+p.stderr);assert p.returncode==0,p.stderr
assert 'PASS 20 epochs' in p.stdout
header=Path('/opt/devkitpro/libounce/include/switch/arm/counter.h');(O/'counter.h').write_bytes(header.read_bytes())
cc='/opt/devkitpro/devkitA64/bin/aarch64-none-elf-g++';flags=json.loads((R/'out/t3030/drv0-compile-receipt.json').read_text())['command'];flags=flags[1:flags.index('-MMD')];probe=subprocess.run([cc,*flags,'-dM','-E','-x','c++','-'],input='#include <switch.h>\n',capture_output=True,text=True);assert probe.returncode==0,probe.stderr
macros=[l for l in probe.stdout.splitlines()if '__SWITCH' in l];(O/'switch-macros.txt').write_text('\n'.join(macros)+'\n')
r=dict(task='T3034',status='QEMU_PASS_CPU_CONVERSION_CONDITIONAL',NRO_sha256=expected,qemu=dict(command=cmd,link=link,run=run,returncode=p.returncode,stdout=p.stdout,test_sha256=sha(S/'test_timestamp.cpp')),clock=dict(register='cntpct_el0',frequency_register='cntfrq_el0 (not sampled by T3030)',header_sha256=sha(header),macros=macros,source_branches={'__SWITCH2__':31250000,'other':19200000},physical_frequency_hz=None,conversion='Conditional; T3030 logs raw CPU ticks and derived ns, but has no runtime CNTFRQ evidence. Do not accept ns/tick or factor 1.627 from derived ns alone.',correction='Retain CPU/GPU ticks. Once counter frequency is independently measured, recompute CPU ns and quantum as 1e9/frequency; do not infer frequency from desired GPU scale.'),limits=['Synthetic QEMU timestamp gates do not execute Vulkan/Horizon or calibrate the physical CPU counter.','T3030 binary unchanged; no FTP; T3021 priority retained.'])
(O/'receipt.json').write_text(json.dumps(r,indent=2)+'\n');print(p.stdout);print(r['status'],macros)

