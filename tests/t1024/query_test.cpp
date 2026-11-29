
extern "C" void t8_diag_reset() {}
int main(){Scheduler s;auto&r=timestamp_rings[&s];r.pool=1;r.bits=64;r.period=1;
 BeginTimestamp(&s);assert(begins==1);lift_instrumentation_set(1);EndTimestamp(&s,1);assert(ends==1);
 CollectTimestamps(&s);assert(r.ticks[0]==1);ready=true;CollectTimestamps(&s);assert(!r.ticks[0] && T8::Profile::gpu_ts_submits==0 && reads==0);
 auto old=begins;for(unsigned i=0;i<10000;++i){BeginTimestamp(&s);EndTimestamp(&s,i+2);}assert(begins==old && ends==1);
 lift_instrumentation_set(0);BeginTimestamp(&s);EndTimestamp(&s,10002);CollectTimestamps(&s);assert(T8::Profile::gpu_ns==20 && T8::Profile::gpu_ts_submits==1);
 BeginTimestamp(&s);lift_instrumentation_set(1);lift_instrumentation_set(0);EndTimestamp(&s,10003);CollectTimestamps(&s);assert(T8::Profile::gpu_ts_submits==1);
 puts("PASS actual timestamp ring: close across transition, retain pending, discard old generations, 10000 light submits without queries, resume");}
