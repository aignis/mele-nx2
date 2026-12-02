/* Observation only. Links below follow the executed cb0384/cb0411 loads;
 * raw pointers and class chains are evidence, never assumed pawn offsets. */
static void t1984_object(FILE *f,const char *label,uint64_t p) {
 struct world_result r=wdecode(t1948_read,LIFT_GUEST_SIZE,p);
 fprintf(f,",\"%s_identity\":{\"address\":\"0x%llx\",\"valid\":%s,\"names\":[",label,(unsigned long long)p,r.valid?"true":"false");
 for(unsigned i=0;i<r.count;i++){if(i)fputc(',',f);wjson_string(f,r.nodes[i].name);}fprintf(f,"]}");
 t1957_dump(f,label,p,1536);
 uint64_t cls=t1957_q(p+0x58);
 struct world_result c=wdecode(t1948_read,LIFT_GUEST_SIZE,cls);
 fprintf(f,",\"%s_class\":[",label);
 for(unsigned i=0;i<c.count;i++){if(i)fputc(',',f);wjson_string(f,c.nodes[i].name);}fprintf(f,"]");
}
static void t1984_state(unsigned pc,int force) {
 static time_t last;struct timespec now;if(clock_gettime(CLOCK_MONOTONIC,&now))return;
 if(!force && now.tv_sec-last<30)return;last=now.tv_sec;
 FILE *f=fopen("t1984-state.jsonl","a");if(!f)_exit(157);
 uint64_t world=t1957_q(0x275a880),manager=t1957_q(0x27569a8),source=t1957_q(manager+0x1f0);
 uint64_t group=t1957_q(world+0x90),array=t1957_q(group+0x68),controller=t1957_q(array);
 fprintf(f,"{\"monotonic\":%lld,\"guest_pc\":\"0x%x\",\"neutral\":%u,\"group\":\"0x%llx\",\"controller_array\":\"0x%llx\"",(long long)now.tv_sec,pc,t1957_neutral,(unsigned long long)group,(unsigned long long)array);
 t1984_object(f,"world",world);t1984_object(f,"source",source);t1984_object(f,"controller",controller);
 /* The first level actor is WorldInfo; the previous field label is historical.
  * Inspect the bounded actor array, selecting only decoded Pawn/Controller classes. */
 uint32_t count=0;t1948_read(group+0x70,&count,4);
 fprintf(f,",\"actor_count\":%u,\"actor_limit\":4096",count);
 if(count<=4096 && wrange(array,(size_t)count*8,LIFT_GUEST_SIZE))for(uint32_t i=0;i<count;i++){
  uint64_t a=t1957_q(array+(uint64_t)i*8);struct world_result c=wdecode(t1948_read,LIFT_GUEST_SIZE,t1957_q(a+0x58));
  if(!c.valid || !(strstr(c.nodes[0].name,"Pawn")||strstr(c.nodes[0].name,"Controller")))continue;
  char label[40];snprintf(label,sizeof label,"actor_%u",i);t1984_object(f,label,a);
 }
 /* Decode candidate FNames with offsets retained; semantic attribution remains
  * separate from a matching name. Copying names alone never closes restoration. */
 for(unsigned off=0x4c0;source && off<0x580;off+=4){
  struct wnode n={0};const char *err="ok";
  if(!t1948_read(source+off,&n.id,4)||!t1948_read(source+off+4,&n.number,4)||n.number>256)continue;
  if(wname(t1948_read,LIFT_GUEST_SIZE,&n,&err)){
   fprintf(f,",\"source_fname_%x\":",off);wjson_string(f,n.name);
  }
 }
 /* Source fields include serialized strings/arrays. Copy bounded pointees,
  * retaining offsets so MapName is established by dataflow, not a scan hit. */
 for(unsigned off=0x60;source && off<0x400;off+=8){char label[40];snprintf(label,sizeof label,"source_p_%x",off);t1957_dump(f,label,t1957_q(source+off),128);}
 /* Pawn candidates require UObject class identity; do not treat +0x70 as pawn. */
 for(unsigned off=0x60;controller && off<0x600;off+=8){
  uint64_t p=t1957_q(controller+off);if(!wrange(p,0x60,LIFT_GUEST_SIZE))continue;
  struct world_result cls=wdecode(t1948_read,LIFT_GUEST_SIZE,t1957_q(p+0x58));
  if(!cls.valid)continue;
  char label[40];snprintf(label,sizeof label,"controller_p_%x",off);t1984_object(f,label,p);
 }
 fprintf(f,"}\n");fclose(f);dprintf(1,"T1984_STATE pc=0x%x world=0x%llx controller=0x%llx neutral=%u\n",pc,(unsigned long long)world,(unsigned long long)controller,t1957_neutral);
}
