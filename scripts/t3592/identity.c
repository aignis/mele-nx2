#include "lift_session.c"
#include <assert.h>
static int drained;
int lift_capture_exit_active(void){return 1;}
int lift_capture_exit_closed(void){return drained;}
void lift_capture_io_report(const char*s,int e){(void)s;(void)e;}
void pf_switch_stop(void){}
int main(void){
 strcpy(session_build,"11111111111111111111111111111111");
 strcpy(session_run,"22222222222222222222222222222222");
 session_active=1;lift_session_end();assert(!session_active);
 assert(!strcmp(lift_session_build(),"11111111111111111111111111111111"));
 assert(!strcmp(lift_session_run(),"22222222222222222222222222222222"));
 errno=0;assert(!lift_session_start("new","33333333333333333333333333333333",4,5)&&errno==EBUSY);
 errno=0;assert(!lift_session_reserve("new","33333333333333333333333333333333",4,5)&&errno==EBUSY);
 assert(!strcmp(lift_session_build(),"11111111111111111111111111111111"));
 puts("PASS persistent identity through real session_end; restart/reserve blocked while writers pending");
}
