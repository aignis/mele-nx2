from pathlib import Path
import argparse,subprocess,json
R=Path(__file__).resolve().parents[2];p=argparse.ArgumentParser();p.add_argument('--out',type=Path,required=True);a=p.parse_args();O=a.out.resolve();O.mkdir(parents=True,exist_ok=False)
(O/'probe.c').write_text(r'''#include <stdio.h>
#include <string.h>
#include <stdlib.h>
#include <errno.h>
extern unsigned lift_cpp_decode_enabled,lift_cpp_decode_access_mode,lift_cpp_decode_flags_enabled;
extern void lift_cpp_decode_boot(void);
static const char*input,*flags;
FILE*test_fopen(const char*path,const char*mode){
 if(strcmp(mode,"rb"))abort(); const char*value=!strcmp(path,"sdmc:/me1/cpu-decode.txt")?input:!strcmp(path,"sdmc:/me1/cpu-decode-flags.txt")?flags:NULL; if(!value)abort();
 if(!strcmp(value,"MISSING")){errno=ENOENT;return NULL;}
 if(!strcmp(value,"ERROR")){errno=EACCES;return NULL;}
 FILE*f=tmpfile();if(!f)abort();fwrite(value,1,strlen(value),f);rewind(f);return f;
}
int main(int argc,char**argv){if(argc!=5)return 2;input=argv[1];flags=argv[3];lift_cpp_decode_boot();unsigned saved=lift_cpp_decode_enabled,saved_flags=lift_cpp_decode_flags_enabled;input=saved?"arm64":"cpp";flags=saved_flags?"eager":"conservative";lift_cpp_decode_boot();if(saved_flags!=(unsigned)atoi(argv[4])||saved_flags!=lift_cpp_decode_flags_enabled||saved!=(unsigned)atoi(argv[2])||lift_cpp_decode_enabled!=saved||lift_cpp_decode_access_mode)return 3;puts("SELECTOR PASS frozen=1 independent=1");}
''')
cc=['/usr/lib/llvm-19/bin/clang','-O2','-fsanitize=address,undefined','-fno-sanitize-recover=all','-Wall','-Wextra','-Werror']
subprocess.run(cc+['-Dfopen=test_fopen','-c',str(R/'tests/t1192/select.c'),'-o',str(O/'select.o')],check=True)
subprocess.run(cc+[str(O/'probe.c'),str(O/'select.o'),'-o',str(O/'probe')],check=True)
rows=[]
for value,expected in [('cpp',1),('cpp\n',1),('arm64',0),('arm64\n',0),('',0),('CPP',0),('cpp\n\n',0),('cpp ',0),('MISSING',0),('ERROR',0),('x'*32,0)]:
 for flag,ef in [('conservative',1),('conservative\n',1),('eager',0),('eager\n',0),('MISSING',0),('ERROR',0),('',0),('Conservative',0),('conservative ',0),('conservative\n\n',0),('x'*32,0)]:
  v=subprocess.run([str(O/'probe'),value,str(expected),flag,str(ef)],capture_output=True,text=True);rows.append(dict(value=value,expected=expected,flag=flag,expected_flag=ef,rc=v.returncode,output=v.stdout+v.stderr));assert v.returncode==0,v.stdout+v.stderr
(O/'result.json').write_text(json.dumps(dict(status='PASS',sanitizers='host ASan/UBSan',cases=rows),indent=2));print('SELECTOR PASS',len(rows))
