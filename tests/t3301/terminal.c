#include <assert.h>
#include <stdio.h>
#include <stdlib.h>
#include <errno.h>
#include "../../runtime/switch/source/lift_terminal_record.c"
int main(int argc,char **argv){
 assert(argc==3);assert(lift_terminal_init(argv[1],"build","run"));
 FILE *f=fopen(argv[2],"rb");assert(f);int c;
 while((c=fgetc(f))!=EOF){char b=(char)c;errno=ERANGE;lift_terminal_stderr(&b,1);assert(errno==ERANGE);}fclose(f);
 const char *p[]={"T8B_ERROR ","operation=close message=failed errno=5", " io_error=", "18446744073709551615", "\n", "error missing\n"};
 for(unsigned i=0;i<sizeof(p)/sizeof(p[0]);i++)lift_terminal_stderr(p[i],strlen(p[i]));
 lift_terminal_stderr("io_error=0\nio_error=17\n",strlen("io_error=0\nio_error=17\n"));
 char longline[7001];memset(longline,'x',sizeof(longline));longline[7000]='\n';lift_terminal_stderr(longline,sizeof(longline));
 return 0;
}
