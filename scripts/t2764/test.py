from pathlib import Path
import subprocess,sys,json,shutil,tempfile,importlib.util
R=Path(sys.argv[1]);O=Path(sys.argv[2]);O.mkdir(parents=True,exist_ok=True);B=Path(tempfile.mkdtemp(prefix='t2764-',dir='/tmp/me1-build'));rows=[]
for mode,flags in [('plain',[]),('asan-ubsan',['-fsanitize=address,undefined'])]:
 exe=B/mode;cmd=['clang++-19','-std=c++23','-O1','-g','-pthread','-DR0V3_TEST',*flags,'-I'+str(R/'runtime/switch/source/t2736'),'-I/mnt/v/masseffect/me1-sw2/out/t2736/source/renderer/base133/layers/01',str(R/'scripts/t2764/fixture.cpp'),'-o',str(exe)]
 p=subprocess.run(cmd,capture_output=True,text=True);(O/(mode+'-compile.log')).write_text(p.stdout+p.stderr);assert p.returncode==0,p.stderr
 for scenario in range(15):
  path=B/(mode+'-'+str(scenario));work=B/(path.name+'-cwd');work.mkdir();p=subprocess.run([str(exe),str(path),str(scenario)],cwd=work,capture_output=True,text=True,timeout=60);assert p.returncode==0,p.stdout+p.stderr
  file=Path(str(path)+'.partial');
  if file.exists():shutil.copyfile(file,O/file.name)
  rows.append(dict(mode=mode,scenario=scenario,status='PASS'));(O/(path.name+'.log')).write_text(p.stdout+p.stderr)
# Actual HUD prefix is independent of hidden monitor/menu content.
s=(R/'runtime/switch/source/lift_overlay.c').read_text();body=s[s.index('void lift_overlay_get_hud_lines(char *dst,size_t n) {'):s.index('void lift_overlay_sample_system(void)')]
host='#include <stdio.h>\n#include <string.h>\n#include <assert.h>\n__attribute__((weak)) const char *lift_r0v3_status_text(void){return "CP: ERROR E/S";}\nstatic void overlay_hud_lines_impl(char*d,size_t n){if(n)*d=0;}\n'+body+'\nint main(void){char b[128];lift_overlay_get_hud_lines(b,sizeof b);assert(strstr(b,"CP: ERROR E/S"));char tiny[2];lift_overlay_get_hud_lines(tiny,2);assert(tiny[1]==0);}\n'
(B/'hud.c').write_text(host);subprocess.run(['cc','-Wall','-Wextra','-Werror',str(B/'hud.c'),'-o',str(B/'hud')],check=True);subprocess.run([str(B/'hud')],check=True);rows.append(dict(mode='host',scenario='actual_wrapper_hidden_hud_and_truncation',status='PASS'))
(O/'tests.json').write_text(json.dumps(dict(task='T2764',tests=rows,scope='Directed status/durability injection; no Owners reproduction or physical UI proof'),indent=2)+'\n');print('PASS',len(rows))
