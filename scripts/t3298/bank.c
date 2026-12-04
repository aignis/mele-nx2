#include "lift_capture_exit.h"
#include <assert.h>
#include <string.h>
#include <stdlib.h>
#include <errno.h>
const char*lift_session_build(void){return "bank-build";}
const char*lift_session_run(void){return "bank-run";}
int lift_session_path(char*out,size_t cap,const char*name){snprintf(out,cap,"%s/%s",getenv("BANK_OUT"),name);return 1;}
int main(int argc,char**argv){
 assert(lift_capture_exit_begin(1));assert(lift_capture_image_arm(123));assert(!lift_capture_image_arm(456));
 uint64_t mark=0;assert(!lift_capture_image_claim(&mark));
 FILE*f=lift_capture_io_open("/tmp/t3298-base","w");assert(f);assert(!lift_capture_io_close(f));
 assert(!lift_capture_exit_closed());assert(!lift_capture_exit_poll(999999));
 lift_capture_image_ready();assert(lift_capture_image_claim(&mark));assert(mark==123);assert(!lift_capture_image_claim(&mark));
 if(!strcmp(argv[1],"gpu"))lift_capture_image_fail("image_allocation",EIO);
 else {unsigned char pixels[8]={10,20,30,255,255,255,255,255};if(!strcmp(argv[1],"white"))memset(pixels,255,sizeof pixels);
 int ok=lift_capture_image_save(pixels,2,1,1,mark,987,42);assert(ok==!strcmp(argv[1],"ok"));}
 assert(lift_capture_exit_closed());assert(!!lift_capture_exit_error()==!!strcmp(argv[1],"ok"));
 assert(!lift_capture_exit_poll(100));lift_capture_exit_presented(100);assert(!lift_capture_exit_poll(2099));assert(lift_capture_exit_poll(2100));return 0;
}
