#include <unistd.h>
void lift_capture_io_report(const char*s,int e){(void)s;(void)e;}
int lift_capture_exit_active(void){return 0;}
int lift_capture_fd_close(int f,const char*s){(void)s;return f>=0?close(f):0;}
void lift_vc_gpu_hash_metrics(unsigned long *p){for(int i=0;i<5;i++)p[i]=0;}
void pf_switch_stop(void){} void pf_switch_failure(void){}
