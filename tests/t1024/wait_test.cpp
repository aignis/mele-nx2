
extern "C" void t8_diag_reset(){}
int main(){
 auto a=lift_wait_begin(LIFT_WAIT_SLEEP);auto b=lift_wait_begin(LIFT_WAIT_SLEEP);assert(a>1 && b==1 && lift_wait_depth==2);
 lift_instrumentation_set(1);auto c=lift_wait_begin(LIFT_WAIT_SLEEP);assert(!c);lift_wait_end(LIFT_WAIT_SLEEP,c);assert(lift_wait_depth==2);
 lift_instrumentation_set(0);lift_wait_end(LIFT_WAIT_SLEEP,b);lift_wait_end(LIFT_WAIT_SLEEP,a);assert(!lift_wait_depth && !lift_wait_ns[LIFT_WAIT_SLEEP]);
 for(unsigned i=0;i<10000;i++){a=lift_wait_begin(LIFT_WAIT_SPIN);lift_instrumentation_set(1);lift_instrumentation_set(0);lift_wait_end(LIFT_WAIT_SPIN,a);assert(!lift_wait_depth && !lift_wait_ns[LIFT_WAIT_SPIN]);}
 a=lift_wait_begin(LIFT_WAIT_SLEEP);lift_wait_end(LIFT_WAIT_SLEEP,a);assert(lift_wait_ns[LIFT_WAIT_SLEEP]>0);
 puts("PASS actual wait implementation: nested balance, zero tokens, 10000 generation crossings, resume");
}
