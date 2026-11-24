/* Trace sink implementation. Included by lift_session.c for one descriptor owner. */
enum { TRACE_FILE_HEADER=128, TRACE_RECORD_HEADER=48, TRACE_STATE_OPEN=1, TRACE_STATE_FAILED=2, TRACE_STATE_CLOSED=3 };
typedef struct {uint32_t size;unsigned char bytes[TRACE_RECORD_HEADER+LIFT_TRACE_MAX_PAYLOAD];} TraceSlot;
static TraceSlot trace_slots[LIFT_TRACE_QUEUE_RECORDS];
static unsigned trace_queue_lock,trace_writer_lock,trace_head,trace_tail,trace_count,trace_state;
static int trace_fd=-1;
static uint64_t trace_reserved,trace_tick;
static LiftTraceStatus trace_status;
#define TRACE_LOAD(field) __atomic_load_n(&trace_status.field,__ATOMIC_RELAXED)
#define TRACE_ADD(field,n) __atomic_fetch_add(&trace_status.field,(uint64_t)(n),__ATOMIC_RELAXED)
static void trace_u32(unsigned char *p,uint32_t v){for(unsigned i=0;i<4;i++)p[i]=(unsigned char)(v>>(8*i));}
static void trace_u64(unsigned char *p,uint64_t v){for(unsigned i=0;i<8;i++)p[i]=(unsigned char)(v>>(8*i));}
static uint32_t trace_crc_part(uint32_t crc,const unsigned char *p,size_t n){while(n--){crc^=*p++;for(unsigned i=0;i<8;i++)crc=(crc>>1)^(UINT32_C(0xedb88320)&(0-(crc&1)));}return crc;}
static void trace_header(unsigned char *out,uint32_t kind,uint32_t size,uint64_t seq,uint64_t submit,uint64_t tick){
 memset(out,0,TRACE_RECORD_HEADER);trace_u32(out,UINT32_C(0x35425254));out[4]=1;out[6]=TRACE_RECORD_HEADER;
 trace_u32(out+8,kind);trace_u32(out+12,size);trace_u64(out+16,seq);trace_u64(out+24,submit);trace_u64(out+32,tick);
}
static void trace_finish_record(unsigned char *out,uint32_t size){uint32_t crc=trace_crc_part(UINT32_MAX,out,40);crc=trace_crc_part(crc,out+TRACE_RECORD_HEADER,size);trace_u32(out+40,~crc);}
static void trace_error(const char *stage,int code){
 if(!code)code=EIO;
 __atomic_store_n(&trace_status.last_errno,(uint64_t)code,__ATOMIC_RELAXED);
 __atomic_store_n(&trace_state,TRACE_STATE_FAILED,__ATOMIC_RELEASE);
 char line[200];int n=snprintf(line,sizeof line,"TRACE_ERROR build=%s run=%s tick_ns=%llu stage=%s errno=%d\n",session_build,session_run,(unsigned long long)__atomic_load_n(&trace_tick,__ATOMIC_RELAXED),stage,code);
 if(n>0&&(size_t)n<sizeof line){lock(&partial_lock);(void)partial_write_locked(line,(size_t)n);unlock(&partial_lock);}
}
int lift_session_trace_attach(const char *path,uint64_t tick){
 lock(&trace_writer_lock);int ok=0;
 if(trace_fd>=0 || __atomic_load_n(&trace_state,__ATOMIC_ACQUIRE)){unlock(&trace_writer_lock);return 0;}
 __atomic_store_n(&trace_tick,tick,__ATOMIC_RELAXED);
 if(!session_active || !path || !strcmp(path,session_path) || !strcmp(path,session_extra_path)){trace_error("attach",EINVAL);unlock(&trace_writer_lock);return 0;}
 trace_fd=open(path,O_WRONLY|O_CREAT|O_APPEND,0666);
 if(trace_fd<0)trace_error("open",errno);
 else {
  unsigned char header[TRACE_FILE_HEADER]={0};memcpy(header,"LIFT5B01",8);trace_u32(header+8,1);trace_u32(header+12,TRACE_FILE_HEADER);
  memcpy(header+16,session_build,32);memcpy(header+48,session_run,32);trace_u64(header+80,tick);trace_u64(header+88,LIFT_TRACE_SESSION_BYTES);
  trace_u32(header+96,LIFT_TRACE_MAX_PAYLOAD);trace_u32(header+100,LIFT_TRACE_QUEUE_RECORDS);trace_u32(header+124,~trace_crc_part(UINT32_MAX,header,124));
  if(!session_write_all(trace_fd,(const char*)header,sizeof header))trace_error("header_write",errno);
  else if(fsync(trace_fd)!=0){TRACE_ADD(fsync_errors,1);trace_error("header_fsync",errno);}
  else {trace_reserved=sizeof header;__atomic_store_n(&trace_state,TRACE_STATE_OPEN,__ATOMIC_RELEASE);ok=1;}
 }
 unlock(&trace_writer_lock);return ok;
}
int lift_session_trace_emit(uint32_t kind,uint64_t submit,uint64_t tick,const void *data,uint32_t size){
 uint64_t seq=TRACE_ADD(attempted,1)+1;
 if(!kind || kind>=LIFT_TRACE_STATUS_KIND || size>LIFT_TRACE_MAX_PAYLOAD || (size&&!data)){TRACE_ADD(dropped_invalid,1);return LIFT_TRACE_INVALID;}
 if(__atomic_exchange_n(&trace_queue_lock,1,__ATOMIC_ACQUIRE)){TRACE_ADD(dropped_busy,1);return LIFT_TRACE_BUSY;}
 int rc=LIFT_TRACE_OK;
 if(__atomic_load_n(&trace_state,__ATOMIC_ACQUIRE)!=TRACE_STATE_OPEN){TRACE_ADD(dropped_unavailable,1);rc=LIFT_TRACE_UNAVAILABLE;}
 else if(trace_count==LIFT_TRACE_QUEUE_RECORDS){TRACE_ADD(dropped_queue,1);rc=LIFT_TRACE_QUEUE_FULL;}
 else if(trace_reserved> LIFT_TRACE_SESSION_BYTES-LIFT_TRACE_FINAL_RESERVE-(TRACE_RECORD_HEADER+size)){TRACE_ADD(dropped_budget,1);rc=LIFT_TRACE_QUOTA;}
 else {
  TraceSlot *slot=&trace_slots[trace_tail];slot->size=TRACE_RECORD_HEADER+size;
  trace_header(slot->bytes,kind,size,seq,submit,tick);if(size)memcpy(slot->bytes+TRACE_RECORD_HEADER,data,size);
  trace_tail=(trace_tail+1)%LIFT_TRACE_QUEUE_RECORDS;trace_count++;trace_reserved+=slot->size;
  TRACE_ADD(accepted,1);TRACE_ADD(bytes_accepted,slot->size);TRACE_ADD(queued,1);
 }
 unlock(&trace_queue_lock);return rc;
}
void lift_session_trace_snapshot(LiftTraceStatus *out){
 if(!out)return;
#define TRACE_COPY(f) out->f=TRACE_LOAD(f)
 TRACE_COPY(attempted);TRACE_COPY(accepted);TRACE_COPY(written);TRACE_COPY(dropped_busy);TRACE_COPY(dropped_queue);TRACE_COPY(dropped_budget);TRACE_COPY(dropped_invalid);TRACE_COPY(dropped_unavailable);TRACE_COPY(write_failed);TRACE_COPY(bytes_accepted);TRACE_COPY(bytes_written);TRACE_COPY(queued);TRACE_COPY(last_errno);TRACE_COPY(flushes);TRACE_COPY(fsync_errors);TRACE_COPY(final);
#undef TRACE_COPY
}
static int trace_control(uint64_t tick,int final){
 unsigned char data[TRACE_RECORD_HEADER+16*8];LiftTraceStatus s;lift_session_trace_snapshot(&s);s.final=final!=0;
 uint64_t fields[16]={s.attempted,s.accepted,s.written,s.dropped_busy,s.dropped_queue,s.dropped_budget,s.dropped_invalid,s.dropped_unavailable,s.write_failed,s.bytes_accepted,s.bytes_written,s.queued,s.last_errno,s.flushes,s.fsync_errors,s.final};
 trace_header(data,LIFT_TRACE_STATUS_KIND,sizeof fields,0,0,tick);for(unsigned i=0;i<16;i++)trace_u64(data+TRACE_RECORD_HEADER+8*i,fields[i]);trace_finish_record(data,sizeof fields);
 lock(&trace_queue_lock);uint64_t limit=final?LIFT_TRACE_SESSION_BYTES:LIFT_TRACE_SESSION_BYTES-LIFT_TRACE_FINAL_RESERVE;
 int fits=trace_reserved<=limit-sizeof data;if(fits)trace_reserved+=sizeof data;unlock(&trace_queue_lock);
 if(!fits)return 1; /* Final reserve guarantees a terminal status even after quota. */
 if(!session_write_all(trace_fd,(const char*)data,sizeof data)){trace_error("status_write",errno);return 0;}return 1;
}
int lift_session_trace_flush(uint64_t tick,int final){
 if(final)lock(&trace_writer_lock);else if(__atomic_exchange_n(&trace_writer_lock,1,__ATOMIC_ACQUIRE))return LIFT_TRACE_BUSY;
 __atomic_store_n(&trace_tick,tick,__ATOMIC_RELAXED);
 unsigned state=__atomic_load_n(&trace_state,__ATOMIC_ACQUIRE);
 if(!state || state==TRACE_STATE_CLOSED){unlock(&trace_writer_lock);return state==TRACE_STATE_CLOSED?(TRACE_LOAD(last_errno)?LIFT_TRACE_IO:LIFT_TRACE_OK):LIFT_TRACE_UNAVAILABLE;}
 if(final){lock(&trace_queue_lock);if(state==TRACE_STATE_OPEN)__atomic_store_n(&trace_state,TRACE_STATE_CLOSED,__ATOMIC_RELEASE);unlock(&trace_queue_lock);}
 TRACE_ADD(flushes,1);int ok=state==TRACE_STATE_OPEN;
 // At most the queue capacity per call; producers never wait for storage.
 for(unsigned i=0;i<LIFT_TRACE_QUEUE_RECORDS;i++){
  TraceSlot copy;
  lock(&trace_queue_lock);
  if(!trace_count){unlock(&trace_queue_lock);break;}
  copy=trace_slots[trace_head];trace_head=(trace_head+1)%LIFT_TRACE_QUEUE_RECORDS;trace_count--;TRACE_ADD(queued,(uint64_t)-1);unlock(&trace_queue_lock);
  if(ok){
   trace_finish_record(copy.bytes,copy.size-TRACE_RECORD_HEADER);
   if(session_write_all(trace_fd,(const char*)copy.bytes,copy.size)){TRACE_ADD(written,1);TRACE_ADD(bytes_written,copy.size);}
   else {trace_error("record_write",errno);ok=0;TRACE_ADD(write_failed,1);}
  }else TRACE_ADD(write_failed,1);
 }
 if(ok)ok=trace_control(tick,final);
 if(ok&&fsync(trace_fd)!=0){TRACE_ADD(fsync_errors,1);trace_error("fsync",errno);ok=0;}
 if(final){
  __atomic_store_n(&trace_status.final,1,__ATOMIC_RELAXED);
  if(trace_fd>=0&&close(trace_fd)!=0){trace_error("close",errno);ok=0;}
  trace_fd=-1;__atomic_store_n(&trace_state,TRACE_STATE_CLOSED,__ATOMIC_RELEASE);
 }
 unlock(&trace_writer_lock);return ok?LIFT_TRACE_OK:LIFT_TRACE_IO;
}
#undef TRACE_LOAD
#undef TRACE_ADD
