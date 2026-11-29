"""Small native/AArch64 regression from actual generated resolver and host I/O."""
import json,subprocess
from pathlib import Path
R=Path(__file__).resolve().parents[2];O=R/'out/t945';D=Path('/home/icasula/e1-t933-game-root/out/t933/delivery')
F=O/'fixture space';(F/'BioGame/CookedOrbis').mkdir(parents=True,exist_ok=True);(F/'Other').mkdir(exist_ok=True)
for f in ['BioGame/CookedOrbis/Coalesced_INT.bin','Other/File.bin','unindexed.bin']:(F/f).write_bytes(b'fixture')
index='BioGame/CookedOrbis/Coalesced_INT.bin\t7\nBioGame/Absent.bin\t7\nOther/File.bin\t7\n'
(O/'filelist.S').write_text('.section .rodata\n.global filelist_start,filelist_end\nfilelist_start:\n.byte '+','.join(str(c) for c in index.encode())+'\nfilelist_end:\n.section .note.GNU-stack,"",%progbits\n')
commands=[]
def run(cmd,cwd):
 commands.append(list(map(str,cmd)))
 z=subprocess.run(list(map(str,cmd)),cwd=cwd,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True)
 (cwd/('log-'+str(len(commands))+'.txt')).write_text(z.stdout)
 assert z.returncode==0,z.stdout
 return z.stdout
for variant,source in [('control',D/'build/sw_libc_shims.c'),('candidate',O/'build/sw_libc_shims.c')]:
 s=source.read_text();body=s[s.index('#define SH_PATH_MAX'):s.index('/* ---- Fios2 files:')]
 lower=s[s.index('static int fios_lower'):s.index('\n',s.index('static int fios_lower'))]
 fl=s[s.index('static int fl_norm(const char *p,'):s.index('static int fl_is_dir(const char *path) {')]
 for arch,cc in [('native','gcc'),('arm64','aarch64-linux-gnu-gcc')]:
  W=O/(variant+'-'+arch);W.mkdir(exist_ok=True)
  (W/'resolver.h').write_text('extern const char filelist_start[], filelist_end[];\n'+body+lower+'\n'+fl)
  flags=['-O2','-g','-ffunction-sections','-fdata-sections','-DME1_HOST_BENCH']
  platform=D/'project/runtime/switch/source/lift_hle_platform.c'
  run([cc,*flags,'-I'+str(platform.parent),'-c',platform,'-o',W/'platform.o'],W)
  exe=W/'test'
  run([cc,*flags,*(['-DCONTROL'] if variant=='control' else []),'-I'+str(W),R/'tests/t945/open_test.c',O/'filelist.S',W/'platform.o','-Wl,--gc-sections','-o',exe],W)
  cmd=([str(exe)] if arch=='native' else ['qemu-aarch64-static','-L','/usr/aarch64-linux-gnu',str(exe)])+[str(F)]
  print(variant,arch,run(cmd,W).strip().splitlines()[-1])
(O/'test-commands.json').write_text(json.dumps(commands,indent=2)+'\n')
