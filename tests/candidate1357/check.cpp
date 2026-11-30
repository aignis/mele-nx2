#include "va1354.h"
#include <cassert>
#include <cstring>
int main(int argc,char**argv){using namespace Guard1357;
 for(const char* s:{"0\n","1\n","1junk","2\n","\n","1 0","0\t\n"}){auto*f=tmpfile();fwrite(s,1,strlen(s),f);rewind(f);bool valid=false;bool on=Parse(f,valid);fclose(f);assert(on==(strcmp(s,"1\n")==0));assert(valid==(strcmp(s,"0\n")==0||strcmp(s,"1\n")==0||strcmp(s,"0\t\n")==0));}
 assert(CoversWindow(0x08000000));assert(!CoversWindow(0x07ffffff));assert(!CoversWindow(0xfe000001));assert(!CoversWindow(UINT64_MAX));
 requested=true;cfg_valid=true;supported=true;feature_enabled=true;created=true;va_valid=true;va=0x08000000;Import(0xffffffff);assert(!coverage);Import(0x100000000);assert(coverage);supported=false;Import(0x100000000);assert(!coverage);supported=true;feature_enabled=false;Import(0x100000000);assert(!coverage);feature_enabled=true;created=false;Import(0x100000000);assert(!coverage);created=true;va=0x100000000;Import(0x100000000);assert(!coverage);
 bool want=argc>1&&strcmp(argv[1],"on")==0;const char* path="/tmp/t1357-freeze.cfg";auto*f=fopen(path,"w");fputs(want?"1\n":"0\n",f);fclose(f);VA1354::FreezeGuard(path);assert(requested==want&&frozen);f=fopen(path,"w");fputs(want?"0\n":"1\n",f);fclose(f);VA1354::FreezeGuard(path);assert(requested==want);unlink(path);
}
