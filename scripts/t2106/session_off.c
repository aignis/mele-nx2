#include "lift_session.h"
#include "capture.h"
#include <assert.h>
#include <errno.h>
#include <stdio.h>
#include <string.h>

unsigned t2106_thread_create_calls;
unsigned t2106_write_calls;
unsigned t2106_open_calls;

int __real_lift_pf_open(void);
int __real_lift_pf_write(const void*,size_t,void*);
int __wrap_lift_pf_open(void){++t2106_open_calls;return __real_lift_pf_open();}
int __wrap_lift_pf_write(const void* p,size_t n,void* u){++t2106_write_calls;return __real_lift_pf_write(p,n,u);}

int main(int argc,char**argv){
 char out[512];
 assert(argc==2);
 pf_switch_init();
 assert(lift_session_reserve(argv[1],"21062106210621062106210621062106",11,12));
 assert(lift_session_path(out,sizeof out,"file.log"));
 assert(strstr(out,lift_session_directory())==out);
 lift_session_end();
 assert(t2106_thread_create_calls==0);
 assert(t2106_open_calls==0);
 assert(t2106_write_calls==0);
 puts("PASS_RESERVED_SESSION_PROFILER_OFF_NO_TASKS_NO_WRITES");
 return 0;
}
