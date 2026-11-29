from pathlib import Path
import json,subprocess
R=Path(__file__).resolve().parents[2];B=R/'out/t1178/build-case';d=json.loads((B/'build.json').read_text())
for label,v in d['variants'].items():
 W=B/label;s=(W/'sw_libc_shims.c').read_text();body=s[s.index('#define SH_PATH_MAX'):s.index('/* ---- Fios2 files:')];lower=s[s.index('static int fios_lower'):s.index('\n',s.index('static int fios_lower'))];fl=s[s.index('static int fl_norm(const char *p,'):s.index('static int fl_is_dir(const char *path) {')]
 (W/'resolver.h').write_text('extern const char filelist_start[], filelist_end[];\n'+body+lower+'\n'+fl)
 objs=[x for x in v['commands'][1] if x.endswith(('/filelist_blob.o','/lift_hle_platform.o'))]
 cmd=['aarch64-linux-gnu-gcc','-O2','-static','-ffunction-sections','-fdata-sections','-I'+str(W),str(R/'tests/t1178/io_probe.c'),*objs,'-Wl,--gc-sections','-o',str(W/'io-probe')]
 z=subprocess.run(cmd,capture_output=True,text=True);(W/'probe-build.log').write_text(z.stdout+z.stderr);assert z.returncode==0,z.stderr
 print(label,'PROBE BUILD PASS')
