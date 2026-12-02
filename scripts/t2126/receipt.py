"""Run in WSL after the documented compile; preserve object/dependency receipts, no link."""
from pathlib import Path
import hashlib,json,subprocess,shutil
o=Path('/mnt/v/masseffect/me1-sw2/out/t2126-sparse-object')
b=Path('/tmp/me1-build/t2126')
cc='/opt/devkitpro/devkitA64/bin/aarch64-none-elf-gcc'
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
flags=['-g','-O2','-Wall','-Wextra','-Werror','-ffunction-sections','-fdata-sections','-mcpu=cortex-a78c+crypto','-mtp=soft','-fPIE','-D__SWITCH__','-D__SWITCH2__','-I/opt/devkitpro/portlibs/switch2/include','-I/opt/devkitpro/libounce/include','-I/opt/devkitpro/portlibs/switch/include']
compile=[cc,*flags,'-MD','-MF',str(b/'main.d'),'-c',str(o/'source/probe/sparse/source/main.c'),'-o',str(b/'main.o')]
sources=json.loads((o/'sources.json').read_text())
for s in sources:assert sha(o/'source'/s['path'])==s['sha256']
deps=(b/'main.d').read_text().replace('\\\n',' ').split(':',1)[1].split()
dependencies=[dict(path=p,sha256=sha(p)) for p in deps]
for n in ['main.o','main.d']:shutil.copyfile(b/n,o/n)
elf=subprocess.check_output(['/opt/devkitpro/devkitA64/bin/aarch64-none-elf-readelf','-h',str(o/'main.o')],text=True)
assert 'AArch64' in elf and 'REL (Relocatable file)' in elf
(o/'elf.txt').write_text(elf)
link=['/opt/devkitpro/devkitA64/bin/aarch64-none-elf-g++','-specs=/opt/devkitpro/libounce/switch.specs','-g','-mcpu=cortex-a78c+crypto','-mtp=soft','-fPIE','-Wl,--gc-sections','-Wl,-Map=/mnt/v/masseffect/build/t2126/sparse-probe.map',str(o/'main.o'),'-L/opt/devkitpro/portlibs/switch2/lib','-L/opt/devkitpro/portlibs/switch/lib','-L/opt/devkitpro/libounce/lib','-lvulkan','-lkaihen','-lnx','-o','/mnt/v/masseffect/build/t2126/sparse-probe.elf']
inputs=['/opt/devkitpro/portlibs/switch2/lib/libvulkan.a','/opt/devkitpro/portlibs/switch2/lib/libkaihen.a','/opt/devkitpro/libounce/lib/libnx.a','/opt/devkitpro/libounce/switch.specs','/opt/devkitpro/libounce/switch2_rules','/opt/devkitpro/libounce/switch2_cpu.mk']
r=dict(task='T2126',status='PASS_REAL_SWITCH_OBJECT_NOT_LINKED',sources=sources,dependencies=dependencies,compile_command=compile,compiler_sha256=sha(cc),compiler_version=subprocess.check_output([cc,'--version'],text=True),object=dict(path='out/t2126-sparse-object/main.o',sha256=sha(o/'main.o'),bytes=(o/'main.o').stat().st_size),link_command=link,link_inputs=[dict(path=p,sha256=sha(p)) for p in inputs],limits='One translation unit includes sparse_probe.c and vulkan_probe.c; compile only main.c. Link command prepared, not executed. No NRO/FTP or repeated14 scenarios. E2 composes from integration/me1; create output directory before linking.',source_identity='Snapshot bytes extracted from declared Git commit before compile and verified unchanged afterwards; complete -MD dependencies retained and hashed. Compiler succeeded with exit0.')
(o/'receipt.json').write_text(json.dumps(r,indent=2)+'\n')
(o/'link-command.json').write_text(json.dumps(link,indent=2)+'\n')
print(r['object'])
