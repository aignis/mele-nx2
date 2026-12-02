/* Host-only bookkeeping. Called exclusively under the existing provider lock.
 * Exact requested size and latest allocation/reallocation caller;
 * Checked malloc wrapper 0x164a280 uses its caller at guest RSP+16, proven by frozen bytes; no guest bytes changed.
 * No interception of internal same-object realloc calls: outer successful realloc replaces ownership.
 */
#define OWNER_N (1u<<22)
#define GROUP_N (1u<<18)
struct owner {uint32_t p,route;uint64_t usable,n,caller;};
static struct owner owners[OWNER_N];
struct owner_group {uint64_t caller,n,live,blocks;uint32_t route,used;};
static struct owner_group groups[GROUP_N];
static uint64_t owner_live,owner_blocks,owner_adds,owner_dels,owner_miss,owner_overflow,owner_duplicate;
static uint64_t mix(uint64_t x){x^=x>>30;x*=0xbf58476d1ce4e5b9ull;x^=x>>27;x*=0x94d049bb133111ebull;return x^(x>>31);}
static uint32_t owner_route(void){return !ctx.route?0:!strcmp(ctx.route,"hle_dispatch")?1:!strcmp(ctx.route,"fast_malloc")?2:!strcmp(ctx.route,"fast_calloc")?3:!strcmp(ctx.route,"fast_realloc")?4:5;}
static void owners_add(uint64_t p,uint64_t usable,uint64_t n){
 uint32_t first=OWNER_N,i=(uint32_t)mix(p>>4)&(OWNER_N-1);
 for(uint32_t k=0;k<OWNER_N;k++,i=(i+1)&(OWNER_N-1)){
  struct owner *o=&owners[i];if(o->p==p){owner_duplicate++;return;}
  if(o->p==UINT32_MAX && first==OWNER_N)first=i;
  if(!o->p){if(first!=OWNER_N)o=&owners[first];*o=(struct owner){(uint32_t)p,owner_route(),usable,n,ctx.owner_caller};owner_live+=usable;owner_blocks++;owner_adds++;return;}
 }
 if(first!=OWNER_N){owners[first]=(struct owner){(uint32_t)p,owner_route(),usable,n,ctx.owner_caller};owner_live+=usable;owner_blocks++;owner_adds++;return;}owner_overflow++;
}
static void owners_del(uint64_t p){
 uint32_t i=(uint32_t)mix(p>>4)&(OWNER_N-1);
 for(uint32_t k=0;k<OWNER_N;k++,i=(i+1)&(OWNER_N-1)){
  struct owner *o=&owners[i];if(!o->p)break;if(o->p==p){owner_live-=o->usable;owner_blocks--;owner_dels++;o->p=UINT32_MAX;return;}
 }owner_miss++;
}
static void owners_emit(const char *phase,const LiftHeap*h){
 memset(groups,0,sizeof groups);uint64_t group_lost=0,scanned_live=0,scanned_blocks=0,unknown=0;
 for(uint32_t i=0;i<OWNER_N;i++){
  struct owner *o=&owners[i];if(!o->p||o->p==UINT32_MAX)continue;
  scanned_live+=o->usable;scanned_blocks++;if(!o->caller)unknown++;
  uint32_t j=(uint32_t)mix(o->caller^mix(o->n)^o->route)&(GROUP_N-1),k;
  for(k=0;k<GROUP_N;k++,j=(j+1)&(GROUP_N-1)){
   struct owner_group*g=&groups[j];if(!g->used){g->used=1;g->caller=o->caller;g->n=o->n;g->route=o->route;}
   if(g->caller==o->caller&&g->n==o->n&&g->route==o->route){g->live+=o->usable;g->blocks++;break;}
  }if(k==GROUP_N)group_lost++;
 }
 dprintf(1,"T1962_TRACK phase=%s live=%llu blocks=%llu heap_live=%llu heap_blocks=%llu scanned_live=%llu scanned_blocks=%llu missing_free=%llu overflow=%llu duplicate=%llu group_lost=%llu unknown_caller=%llu adds=%llu dels=%llu table_bytes=%zu group_bytes=%zu\n",phase,(unsigned long long)owner_live,(unsigned long long)owner_blocks,(unsigned long long)h->live_bytes,(unsigned long long)h->live_blocks,(unsigned long long)scanned_live,(unsigned long long)scanned_blocks,(unsigned long long)owner_miss,(unsigned long long)owner_overflow,(unsigned long long)owner_duplicate,(unsigned long long)group_lost,(unsigned long long)unknown,(unsigned long long)owner_adds,(unsigned long long)owner_dels,sizeof owners,sizeof groups);
 for(uint32_t j=0;j<GROUP_N;j++){struct owner_group*g=&groups[j];if(g->used)dprintf(1,"T1962_OWNER phase=%s caller=0x%llx n=%llu route=%u live=%llu blocks=%llu\n",phase,(unsigned long long)g->caller,(unsigned long long)g->n,g->route,(unsigned long long)g->live,(unsigned long long)g->blocks);}
}
