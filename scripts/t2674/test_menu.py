from pathlib import Path
import subprocess,tempfile
s=(Path(__file__).resolve().parents[2]/'runtime/switch/source/lift_overlay.c').read_text()
a=s.index('static unsigned overlay_menu_count');b=s.index('void lift_overlay_init',a)
code='#include <stdio.h>\n#include <string.h>\n#include <assert.h>\n'+s[a:b]+'''
int main(void){char rows[12][128];for(unsigned i=0;i<12;i++)snprintf(rows[i],128,"option%u\\nsecond\\rthird",i);for(unsigned sub=0;sub<2;sub++)for(unsigned sel=0;sel<overlay_menu_count(sub);sel++){char dst[2048]="";overlay_menu_rows(dst,sizeof dst,rows,sub,sel);char expected[40];snprintf(expected,sizeof expected,"> option%u second third",sel);assert(strstr(dst,expected));unsigned lines=0;for(char*p=dst;*p;p++){assert(*p!='\\r');lines+=*p=='\\n';}assert(lines==7);}return 0;}
'''
with tempfile.TemporaryDirectory() as t:
 p=Path(t);(p/'menu.c').write_text(code)
 for trace in (0,1):
  subprocess.run(['cc','-Wall','-Wextra','-Werror',f'-DT2624_TRACE={trace}',str(p/'menu.c'),'-o',str(p/'menu')],check=True)
  subprocess.run([str(p/'menu')],check=True)
print('PASS: all selections visible; six single-line rows; trace OFF/ON independent of LIFT_RUNTIME_TRACE')
