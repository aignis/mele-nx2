"""Test the exact SDK-compatible seek/write helpers with interrupted/short writes."""
from pathlib import Path
import json,subprocess,sys
r=Path(__file__).resolve().parents[1];out=Path(sys.argv[1]).resolve();out.mkdir(exist_ok=False)
s=(r/'renderer/switch_videocore/diagnostics/t8_vma_json.cpp').read_text();a=s.index('ssize_t positioned_write(');b=s.index('bool sync(',a);helpers=s[a:b]
source='''#define T8_VMA_TEST_SEEK_WRITE
#include <unistd.h>
#include <fcntl.h>
#include <cerrno>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <cassert>
static unsigned calls;static bool interrupt=true,fail=false;
extern "C" ssize_t __real_write(int,const void*,size_t);
extern "C" ssize_t __wrap_write(int fd,const void *p,size_t n){++calls;if(fail){errno=EIO;return -1;}if(interrupt){interrupt=false;errno=EINTR;return -1;}return __real_write(fd,p,n>2?2:n);}
'''+helpers+'''
int main(){char p0[]="/tmp/seek0-XXXXXX",p1[]="/tmp/seek1-XXXXXX";int a=mkstemp(p0),b=mkstemp(p1);assert(a>=0&&b>=0);assert(__real_write(a,"old padding",11)==11);assert(__real_write(b,"other padding",13)==13);assert(write_all(a,"ABC",3,true,0));assert(write_all(b,"1234",4,true,0));assert(write_all(a,"DEF",3,true,3));assert(ftruncate(a,6)==0&&ftruncate(b,4)==0);char x[16]={},y[16]={};assert(pread(a,x,16,0)==6&&pread(b,y,16,0)==4);assert(!strcmp(x,"ABCDEF")&&!strcmp(y,"1234"));fail=true;assert(!write_all(a,"bad",3,true,0));assert(errno==EIO);assert(!write_all(-1,"bad",3,true,0)&&errno==EBADF);assert(fsync(a)==0&&fsync(b)==0);close(a);close(b);unlink(p0);unlink(p1);printf("SEEK_SERIALIZED_FDS_SHORT_EINTR_AND_FAILURE_PASS calls=%u\\n",calls);}
'''
(out/'test.cpp').write_text(source);commands=[]
for c in [['g++','-std=c++20','-O2','-fsanitize=address,undefined','-fno-sanitize-recover=all','-no-pie',out/'test.cpp','-Wl,--wrap=write','-o',out/'test'],[out/'test']]:
 c=list(map(str,c));p=subprocess.run(c,text=True,stdout=subprocess.PIPE,stderr=subprocess.STDOUT);commands.append({'command':c,'rc':p.returncode});(out/'commands.json').write_text(json.dumps(commands,indent=2)+'\n');(out/('compile.log' if len(commands)==1 else 'run.log')).write_text(p.stdout);assert not p.returncode,p.stdout
print('VMA_SDK_SEEK_WRITE_ASAN_UBSAN_PASS')
