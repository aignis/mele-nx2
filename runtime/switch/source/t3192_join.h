/* SDK types/functions are supplied by the including unit or the fault bank. */
static inline int lift_frame_join_os(Thread* thread,int slot,uint64_t generation){
 int rc=threadWaitForExit(thread);
 if(rc)return rc;
 lift_frame_lifetime(2,slot,generation,(uint32_t)thread->handle);
 return threadClose(thread);
}
