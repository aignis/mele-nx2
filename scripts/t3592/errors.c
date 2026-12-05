#include "lift_capture_exit.c"
#include <assert.h>
#include <string.h>
static unsigned records;
static char saved[256];
void lift_session_log_line(const char*s){++records;snprintf(saved,sizeof saved,"%s",s);}
int main(void){
 char stage[]="original_writer_open";uint64_t before=lift_capture_now_ns();
 lift_capture_io_report(stage,ENOSPC);uint64_t after=lift_capture_now_ns();
 assert(first_error_ns>=before&&first_error_ns<=after);uint64_t stamp=first_error_ns;
 strcpy(stage,"mutated");assert(!strcmp(lift_capture_exit_error_stage(),"original_writer_open"));
 assert(lift_capture_exit_begin(1));assert(lift_capture_exit_error()==ENOSPC);
 lift_capture_io_report("transition_timeout",ETIMEDOUT);lift_capture_io_report("drain_timeout",ETIMEDOUT);
 assert(records==1&&first_error_ns==stamp&&lift_capture_exit_error()==ENOSPC);
 assert(strstr(saved,"stage=original_writer_open")&&strstr(saved,"clock=system_tick_nanoseconds"));
 puts("PASS first error stage/code/time single bounded record; original cause survives begin and later timeouts");
}
