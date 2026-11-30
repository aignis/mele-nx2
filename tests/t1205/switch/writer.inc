/* Dedicated binary stream through existing durable raw_record writer, no
 * profile budget and no ring mutex. Open before guest; only writer task writes.
 * Retain .partial and all committed blocks on fatal, short write or fsync error. */
static int pf_fd=-1;
static char pf_partial[512],pf_complete[512];
int lift_pf_open(void){
 if(!lift_session_path(pf_partial,sizeof pf_partial,"guest-functions.partial") ||
    !lift_session_path(pf_complete,sizeof pf_complete,"guest-functions.bin"))return 0;
 pf_fd=open(pf_partial,O_CREAT|O_EXCL|O_WRONLY,0666);
 if(pf_fd<0){lift_session_boot_trace("profiler.open",-1,errno,pf_partial);return 0;}
 sync_dir(pf_partial);return 1;
}
int lift_pf_write(const void*data,size_t n,void*ctx){
 (void)ctx;int ok=raw_record(pf_fd,data,n);
 if(!ok)lift_session_boot_trace("profiler.write",-1,errno,pf_partial);
 return ok;
}
void lift_pf_close(int complete){
 int ok=1;
 if(pf_fd>=0){if(fsync(pf_fd))ok=0;if(close(pf_fd))ok=0;pf_fd=-1;}
 if(complete&&ok){if(rename(pf_partial,pf_complete))ok=0;else sync_dir(pf_complete);}
 if(!complete||!ok)lift_session_boot_trace("profiler.partial",-1,ok?0:errno,pf_partial);
}
