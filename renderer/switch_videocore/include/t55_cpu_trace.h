// SPDX-License-Identifier: GPL-2.0-or-later
#pragma once
#include <array>
#include <atomic>
#include <chrono>
#include <cstdio>
#include <cstdint>
#include <cstring>
namespace T55 {
constexpr unsigned Capacity=2048, Resources=8192, Words=12;
inline uint64_t Now(){return std::chrono::duration_cast<std::chrono::nanoseconds>(std::chrono::steady_clock::now().time_since_epoch()).count();}
enum class Kind : unsigned { Command, Create, Destroy, Use, Submit, Dependency, Complete, PipelineShader, Marker };
enum Fault : unsigned { None=0, Unknown=1, Dead=2, Generation=4, Range=8, Pending=16, TableFull=32 };
struct Row {uint64_t ordinal{},ns{},queue{},tick{},domain{},object{},generation{},user{},completed{}; Kind kind{};unsigned fault{},count{};const char* name{}; /* static string literal only; never a caller-owned pointer */std::array<uint64_t,Words> words{};};
struct Resource {uint64_t key{},generation{},size{},user{},completed{},queue{},domain{};uint64_t history{},birth{},death{},last_use{},last_complete{};bool cross_domain_pending{}; std::array<uint64_t,8> shaders{};unsigned type{};bool live{};};
// Producer metadata remains under the nonblocking lock. Fatal reads only the
// separately published atomic journal, never mutable metadata or producer rows.
// Two banks retain the prior committed row while its replacement is staged.
struct PublishedRow {
 std::atomic<uint64_t> sequence{};
 std::array<std::atomic<uint64_t>,25> data{};
 void Store(const Row& r){
  sequence.store(0); // invalidate BEFORE touching payload; all operations seq_cst
  uint64_t values[25]={r.ordinal,r.ns,r.queue,r.tick,r.domain,r.object,r.generation,r.user,r.completed,unsigned(r.kind),r.fault,r.count,reinterpret_cast<uintptr_t>(r.name)};
  for(unsigned i=0;i<Words;++i)values[13+i]=r.words[i];
  for(unsigned i=0;i<25;++i){data[i].store(values[i]);
#ifdef T628_PUBLISH_HOOK
   if(i==12)T628_PUBLISH_HOOK(1,r.ordinal);
#endif
  }
#ifdef T628_PUBLISH_HOOK
  T628_PUBLISH_HOOK(2,r.ordinal);
#endif
  sequence.store(r.ordinal);
 }
 bool Read(uint64_t expected,Row& r) const {
  if(sequence.load()!=expected)return false;
  uint64_t v[25];for(unsigned i=0;i<25;++i)v[i]=data[i].load();
  if(sequence.load()!=expected)return false;
  r={};r.ordinal=v[0];r.ns=v[1];r.queue=v[2];r.tick=v[3];r.domain=v[4];r.object=v[5];r.generation=v[6];r.user=v[7];r.completed=v[8];r.kind=Kind(v[9]);r.fault=v[10];r.count=v[11];r.name=reinterpret_cast<const char*>(uintptr_t(v[12]));
  for(unsigned i=0;i<Words;++i)r.words[i]=v[13+i];return true;
 }
};
// Dedicated publication streams: noisy bindings cannot evict lifetime or work history.
constexpr unsigned Lifetimes=16384, SemanticCapacity=8192;
struct Snapshot {
 std::array<PublishedRow,2> banks{};
 std::atomic<uint64_t> version{};
 std::array<std::array<std::atomic<uint64_t>,8>,2> links{};
 uint64_t next{}; // trace lock only
 void Store(Row r,const std::array<uint64_t,8>& metadata){r.ordinal=++next;auto b=(next-1)%2;banks[b].sequence.store(0);for(unsigned i=0;i<8;++i)links[b][i].store(metadata[i]);banks[b].Store(r);version.store(next);}
 bool ReadLinks(Row& r) const {auto v=version.load();auto b=(v-1)%2;if(!v || !banks[b].Read(v,r))return false;for(unsigned i=0;i<8;++i)r.words[i]=links[b][i].load();r.count=8;return banks[b].sequence.load()==v;}
 bool Read(Row& r) const {auto v=version.load();return v && banks[(v-1)%2].Read(v,r);}
};
static_assert(std::atomic<uint64_t>::is_always_lock_free);
// One bounded, nonblocking CPU critical section. Contention is explicitly lost;
// fatal never waits on a producer and never accesses a concurrently written row.
struct Trace {
 std::atomic_flag lock=ATOMIC_FLAG_INIT;
 std::atomic<bool> frozen{false};
 std::atomic<uint64_t> lost{},cost_ns{},attempts{},detail_lost{},binding_lost{},context_lost{},metadata_bytes{},frozen_rejected{};
 std::array<Row,Capacity> rows{}; // producer/test view; NEVER read by fatal
 std::array<std::array<PublishedRow,2>,Capacity> journal{};
 std::atomic<uint64_t> published{},reserved{};
 std::array<Resource,Resources> resources{};
 std::array<Snapshot,Lifetimes> lifetime{};
 std::array<std::array<PublishedRow,2>,SemanticCapacity> semantic{};
 std::atomic<uint64_t> lifetime_used{},lifetime_full{},semantic_end{},semantic_reserved{},snapshot_writes{};
 uint64_t total{},overwritten{},semantic_total{};
 void PublishResource(Resource& r){
  if(!r.history || frozen.load())return;
  Row v{};v.name="lifetime";v.kind=r.live?Kind::Create:Kind::Destroy;v.object=r.key;v.generation=r.generation;v.queue=r.queue;v.domain=r.domain;v.user=r.user;v.completed=r.completed;v.tick=r.user;v.fault=r.cross_domain_pending?Pending:None;
  v.words={r.type,r.size,r.live,r.birth,r.death,r.last_use,r.last_complete,r.shaders[0],r.shaders[1],r.shaders[4],r.shaders[6],r.shaders[7]};v.count=Words;
  lifetime[r.history-1].Store(v,r.shaders);++snapshot_writes;
 }
 void Semantic(Row r){if(frozen.load())return;r.ordinal=++semantic_total;semantic_reserved.store(semantic_total);semantic[(semantic_total-1)%SemanticCapacity][((semantic_total-1)/SemanticCapacity)%2].Store(r);semantic_end.store(semantic_total);}

 std::atomic<uint64_t> table_full{};
 bool Enter(){attempts.fetch_add(1,std::memory_order_relaxed);if(frozen.load(std::memory_order_acquire)){++frozen_rejected;return false;}
 if(lock.test_and_set(std::memory_order_acquire)){lost.fetch_add(1,std::memory_order_relaxed);return false;}
 if(frozen.load(std::memory_order_acquire)){++frozen_rejected;lock.clear(std::memory_order_release);return false;}return true;}
 void Leave(uint64_t start){cost_ns.fetch_add(Now()-start,std::memory_order_relaxed);lock.clear(std::memory_order_release);}
 Resource* Find(unsigned type,uint64_t key,bool create){if(!key)return nullptr;auto start=(key^(key>>19)^type)%Resources;
 for(unsigned i=0;i<Resources;++i){auto& s=resources[(start+i)%Resources];if(s.key==key && s.type==type)return &s;
 if(!s.key){if(create){s.key=key;s.type=type;return &s;}return nullptr;}}if(create)++table_full;return nullptr;}
 void Append(Row row){
  if(frozen.load(std::memory_order_acquire))return;
  row.ordinal=++total;row.ns=Now();reserved.store(total);
#ifdef T628_PUBLISH_HOOK
  T628_PUBLISH_HOOK(0,row.ordinal);
#endif
  if(total>Capacity)++overwritten;rows[(total-1)%Capacity]=row;
  journal[(total-1)%Capacity][((total-1)/Capacity)%2].Store(row);
#ifdef T628_PUBLISH_HOOK
  T628_PUBLISH_HOOK(3,row.ordinal);
#endif
  published.store(total);
  if(row.kind==Kind::Submit || row.kind==Kind::Dependency || row.kind==Kind::Marker || row.kind==Kind::Complete || (row.kind==Kind::Command && row.name && (std::strncmp(row.name,"vkCmd",5)==0 && std::strncmp(row.name+5,"Bind",4)!=0 && std::strncmp(row.name+5,"Push",4)!=0))) {
   Row semantic_row=row;semantic_row.words[11]=row.ordinal;semantic_row.count=Words;Semantic(semantic_row);
  }
 }
 void Record(Row row){auto start=Now();if(!Enter())return;Append(row);Leave(start);}
 uint64_t Life(unsigned type,uint64_t key,uint64_t size,bool create,uint64_t queue=0,uint64_t tick=0){auto start=Now();if(!Enter())return 0;
 Row row{};row.kind=create?Kind::Create:Kind::Destroy;row.name=create?"create":"destroy";row.object=key;row.queue=queue;row.tick=tick;row.words[0]=type;row.words[1]=size;row.count=2;
 auto* s=Find(type,key,create);if(!s)row.fault=Unknown|(create?unsigned(TableFull):0u);else{if(s->live==create)row.fault|=Dead;if(s->user>s->completed || s->cross_domain_pending)row.fault|=Pending;
 if(create){++s->generation;s->size=size;s->live=true;s->shaders={};s->birth=total+1;s->death=s->last_use=s->last_complete=0;
 auto index=lifetime_used.load();if(index<Lifetimes){s->history=index+1;lifetime_used.store(index+1);}else{s->history=0;++lifetime_full;}
 }else {s->live=false;s->death=total+1;}
 row.generation=s->generation;row.user=s->user;row.completed=s->completed;row.domain=s->domain;if(!queue)row.queue=s->queue;}
 if(create && s){s->user=s->completed=s->queue=s->domain=0;s->cross_domain_pending=false;}Append(row);if(s)PublishResource(*s);auto generation=row.generation;Leave(start);return generation;}
 void Use(unsigned type,uint64_t key,uint64_t generation,uint64_t offset,uint64_t size,uint64_t queue,uint64_t tick){auto start=Now();if(!Enter())return;
 Row row{};row.kind=Kind::Use;row.name="use";row.object=key;row.queue=queue;row.tick=tick;row.generation=generation;row.words[0]=type;row.words[1]=offset;row.words[2]=size;row.count=3;
 auto* s=Find(type,key,false);if(!s)row.fault=Unknown;else{if(!s->live)row.fault|=Dead;if(generation && generation!=s->generation)row.fault|=Generation;
 if(offset>s->size || size>s->size-offset)row.fault|=Range;
 // Cross-queue ticks cannot be ordered; retain the queue and flag ambiguity.
 if(s->queue && s->queue!=queue && s->user>s->completed)row.fault|=Pending;
 s->queue=queue;s->user=tick;row.generation=s->generation;row.user=s->user;row.completed=s->completed;row.domain=s->domain;if(!queue)row.queue=s->queue;}
 if(s){s->last_use=total+1;PublishResource(*s);}Append(row);Leave(start);}
 void Complete(uint64_t queue,uint64_t tick,uint64_t domain=0){auto start=Now();if(!Enter())return;for(auto& s:resources)if(s.queue==queue && s.domain==domain && s.user<=tick && s.completed<tick){s.completed=tick;s.last_complete=total+1;PublishResource(s);}
 Row row{};row.kind=Kind::Complete;row.name="complete_observed";row.queue=queue;row.tick=tick;row.domain=domain;Append(row);Leave(start);}
 void Freeze(){frozen.store(true,std::memory_order_release);}
 template<class Emit> void Dump(Emit emit){
 Freeze(); // makes any further Append a no-op, including within an active hook
 char line[1024];auto output=[&](int n){if(n>0 && n<int(sizeof line))emit(line,n);};
 const auto end=published.load();const auto begun=reserved.load();
 const auto kept=end<Capacity?end:Capacity;
 output(std::snprintf(line,sizeof line,"T55_CPU snapshot=1 capacity=%u bytes=%zu total=%llu kept=%llu overwritten=%llu output_omitted=0 contention_lost=%llu table_full=%llu attempts=%llu cost_ns=%llu frozen=1 order=newest_first gpu_prefix_proof=0 resource_capacity=%u binding_capacity=4096 context_capacity=128 detail_lost=%llu binding_lost=%llu context_lost=%llu metadata_bytes=%llu frozen_rejected=%llu gpu_culprit_proof=0 reserved=%llu incomplete=%llu first_sequence=%llu last_sequence=%llu\n",Capacity,sizeof(*this),(unsigned long long)end,(unsigned long long)kept,(unsigned long long)(end>Capacity?end-Capacity:0),(unsigned long long)lost.load(),(unsigned long long)table_full.load(),(unsigned long long)attempts.load(),(unsigned long long)cost_ns.load(),Resources,(unsigned long long)detail_lost.load(),(unsigned long long)binding_lost.load(),(unsigned long long)context_lost.load(),(unsigned long long)metadata_bytes.load(),(unsigned long long)frozen_rejected.load(),(unsigned long long)begun,(unsigned long long)(begun>end?begun-end:0),(unsigned long long)(kept?end-kept+1:0),(unsigned long long)end));
 auto extra=[&](const char* tag,const Row& v){int n=std::snprintf(line,sizeof line,"T657_%s ordinal=%llu object=%llx generation=%llu queue=%llx tick=%llu domain=%llx last_user=%llu completed=%llu kind=%u name=%.96s fault=%u words=",tag,(unsigned long long)v.ordinal,(unsigned long long)v.object,(unsigned long long)v.generation,(unsigned long long)v.queue,(unsigned long long)v.tick,(unsigned long long)v.domain,(unsigned long long)v.user,(unsigned long long)v.completed,unsigned(v.kind),v.name?v.name:"unknown",v.fault);for(unsigned j=0;j<v.count && j<Words && n>0 && n<int(sizeof line)-24;++j)n+=std::snprintf(line+n,sizeof(line)-n,"%s%llx",j?",":"",(unsigned long long)v.words[j]);if(n>0 && n<int(sizeof line)-1){line[n++]='\n';output(n);}};
 const auto lives=lifetime_used.load(),se=semantic_end.load(),sk=se<SemanticCapacity?se:SemanticCapacity;
 output(std::snprintf(line,sizeof line,"T657_CONTRACT lifetime_capacity=%u lifetime_used=%llu lifetime_full=%llu semantic_capacity=%u semantic_total=%llu semantic_overwritten=%llu snapshot_writes=%llu freeze_wait=0 gpu_prefix_proof=0 snapshot_bytes=%zu\n",Lifetimes,(unsigned long long)lives,(unsigned long long)lifetime_full.load(),SemanticCapacity,(unsigned long long)se,(unsigned long long)(se-sk),(unsigned long long)snapshot_writes.load(),sizeof(lifetime)+sizeof(semantic)));
 for(uint64_t i=0;i<lives;++i){Row v{};if(lifetime[i].Read(v)){extra("LIFE",v);Row links{};if(lifetime[i].ReadLinks(links))extra("LINKS",links);else output(std::snprintf(line,sizeof line,"T657_GAP lifetime_links=%llu\n",(unsigned long long)(i+1)));}else output(std::snprintf(line,sizeof line,"T657_GAP lifetime=%llu\n",(unsigned long long)(i+1)));}
 for(uint64_t i=0;i<sk;++i){auto seq=se-i;Row v{};if(semantic[(seq-1)%SemanticCapacity][((seq-1)/SemanticCapacity)%2].Read(seq,v))extra("SEM",v);else output(std::snprintf(line,sizeof line,"T657_GAP semantic=%llu\n",(unsigned long long)seq));}
 uint64_t emitted=0,unavailable=0;
 for(uint64_t i=0;i<kept;++i){const uint64_t sequence=end-i;Row v{};
 if(!journal[(sequence-1)%Capacity][((sequence-1)/Capacity)%2].Read(sequence,v)){
  ++unavailable;output(std::snprintf(line,sizeof line,"T55_GAP sequence=%llu reason=publication_unavailable\n",(unsigned long long)sequence));continue;
 }
 int n=std::snprintf(line,sizeof line,"T55_ROW ordinal=%llu ns=%llu kind=%u name=%.96s queue=%llx tick=%llu domain=%llx object=%llx generation=%llu last_user=%llu completed=%llu fault=%u words=",(unsigned long long)v.ordinal,(unsigned long long)v.ns,unsigned(v.kind),v.name?v.name:"unknown",(unsigned long long)v.queue,(unsigned long long)v.tick,(unsigned long long)v.domain,(unsigned long long)v.object,(unsigned long long)v.generation,(unsigned long long)v.user,(unsigned long long)v.completed,v.fault);
 for(unsigned j=0;j<v.count && j<Words && n>0 && n<int(sizeof line)-24;++j)n+=std::snprintf(line+n,sizeof(line)-n,"%s%llx",j?",":"",(unsigned long long)v.words[j]);if(n>0 && n<int(sizeof line)-1){line[n++]='\n';output(n);++emitted;}}
 output(std::snprintf(line,sizeof line,"T55_END last_sequence=%llu retained=%llu emitted=%llu unavailable=%llu incomplete=%llu complete=%u\n",(unsigned long long)end,(unsigned long long)kept,(unsigned long long)emitted,(unsigned long long)unavailable,(unsigned long long)(begun>end?begun-end:0),unsigned(emitted==kept && !unavailable)));
 }
};
inline Trace trace;
}
