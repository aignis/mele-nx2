// SPDX-License-Identifier: GPL-2.0-or-later
#pragma once
#include <array>
#include <atomic>
#include <chrono>
#include <cstdio>
#include <cstdint>
namespace T55 {
constexpr unsigned Capacity=2048, Resources=8192, Words=12;
inline uint64_t Now(){return std::chrono::duration_cast<std::chrono::nanoseconds>(std::chrono::steady_clock::now().time_since_epoch()).count();}
enum class Kind : unsigned { Command, Create, Destroy, Use, Submit, Dependency, Complete, PipelineShader };
enum Fault : unsigned { None=0, Unknown=1, Dead=2, Generation=4, Range=8, Pending=16, TableFull=32 };
struct Row {uint64_t ordinal{},ns{},queue{},tick{},object{},generation{},user{},completed{}; Kind kind{};unsigned fault{},count{};const char* name{};std::array<uint64_t,Words> words{};};
struct Resource {uint64_t key{},generation{},size{},user{},completed{},queue{};unsigned type{};bool live{};};
// One bounded, nonblocking CPU critical section. Contention is explicitly lost;
// fatal never waits on a producer and never accesses a concurrently written row.
struct Trace {
 std::atomic_flag lock=ATOMIC_FLAG_INIT;
 std::atomic<bool> frozen{false};
 std::atomic<uint64_t> lost{},cost_ns{},attempts{};
 std::array<Row,Capacity> rows{};
 std::array<Resource,Resources> resources{};
 uint64_t total{},overwritten{},table_full{};
 bool Enter(){attempts.fetch_add(1,std::memory_order_relaxed);if(frozen.load(std::memory_order_acquire))return false;
 if(lock.test_and_set(std::memory_order_acquire)){lost.fetch_add(1,std::memory_order_relaxed);return false;}
 if(frozen.load(std::memory_order_acquire)){lock.clear(std::memory_order_release);return false;}return true;}
 void Leave(uint64_t start){cost_ns.fetch_add(Now()-start,std::memory_order_relaxed);lock.clear(std::memory_order_release);}
 Resource* Find(unsigned type,uint64_t key,bool create){if(!key)return nullptr;auto start=(key^(key>>19)^type)%Resources;
 for(unsigned i=0;i<Resources;++i){auto& s=resources[(start+i)%Resources];if(s.key==key && s.type==type)return &s;
 if(!s.key){if(create){s.key=key;s.type=type;return &s;}return nullptr;}}if(create)++table_full;return nullptr;}
 void Append(Row row){row.ordinal=++total;row.ns=Now();if(total>Capacity)++overwritten;rows[(total-1)%Capacity]=row;}
 void Record(Row row){auto start=Now();if(!Enter())return;Append(row);Leave(start);}
 uint64_t Life(unsigned type,uint64_t key,uint64_t size,bool create,uint64_t queue=0,uint64_t tick=0){auto start=Now();if(!Enter())return 0;
 Row row{};row.kind=create?Kind::Create:Kind::Destroy;row.name=create?"create":"destroy";row.object=key;row.queue=queue;row.tick=tick;row.words[0]=type;row.words[1]=size;row.count=2;
 auto* s=Find(type,key,create);if(!s)row.fault=Unknown|(create?unsigned(TableFull):0u);else{if(s->live==create)row.fault|=Dead;if(s->user>s->completed)row.fault|=Pending;
 if(create){++s->generation;s->size=size;s->live=true;}else s->live=false;
 row.generation=s->generation;row.user=s->user;row.completed=s->completed;}
 Append(row);auto generation=row.generation;Leave(start);return generation;}
 void Use(unsigned type,uint64_t key,uint64_t generation,uint64_t offset,uint64_t size,uint64_t queue,uint64_t tick){auto start=Now();if(!Enter())return;
 Row row{};row.kind=Kind::Use;row.name="use";row.object=key;row.queue=queue;row.tick=tick;row.generation=generation;row.words[0]=type;row.words[1]=offset;row.words[2]=size;row.count=3;
 auto* s=Find(type,key,false);if(!s)row.fault=Unknown;else{if(!s->live)row.fault|=Dead;if(generation && generation!=s->generation)row.fault|=Generation;
 if(offset>s->size || size>s->size-offset)row.fault|=Range;
 // Cross-queue ticks cannot be ordered; retain the queue and flag ambiguity.
 if(s->queue && s->queue!=queue && s->user>s->completed)row.fault|=Pending;
 s->queue=queue;s->user=tick;row.generation=s->generation;row.user=s->user;row.completed=s->completed;}
 Append(row);Leave(start);}
 void Complete(uint64_t queue,uint64_t tick){auto start=Now();if(!Enter())return;for(auto& s:resources)if(s.queue==queue && s.user<=tick)s.completed=tick;
 Row row{};row.kind=Kind::Complete;row.name="complete_observed";row.queue=queue;row.tick=tick;Append(row);Leave(start);}
 void Freeze(){frozen.store(true,std::memory_order_release);}
 template<class Emit> void Dump(Emit emit,unsigned budget=64){
 char line[768];auto output=[&](int n){if(n>0 && n<int(sizeof line))emit(line,n);};
 if(lock.test_and_set(std::memory_order_acquire)){output(std::snprintf(line,sizeof line,"T55_CPU snapshot=unavailable producer_busy=1 capacity=%u lost=%llu\n",Capacity,(unsigned long long)lost.load()));return;}
 auto kept=total<Capacity?total:Capacity;if(kept>budget)kept=budget;
 output(std::snprintf(line,sizeof line,"T55_CPU snapshot=1 capacity=%u bytes=%zu total=%llu kept=%llu overwritten=%llu output_omitted=%llu contention_lost=%llu table_full=%llu attempts=%llu cost_ns=%llu frozen=%u order=newest_first gpu_prefix_proof=0\n",Capacity,sizeof(*this),(unsigned long long)total,(unsigned long long)kept,(unsigned long long)overwritten,(unsigned long long)((total<Capacity?total:Capacity)-kept),(unsigned long long)lost.load(),(unsigned long long)table_full,(unsigned long long)attempts.load(),(unsigned long long)cost_ns.load(),unsigned(frozen.load())));
 for(uint64_t i=0;i<kept;++i){const auto& v=rows[(total-i-1)%Capacity];
 int n=std::snprintf(line,sizeof line,"T55_ROW ordinal=%llu ns=%llu kind=%u name=%s queue=%llx tick=%llu object=%llx generation=%llu last_user=%llu completed=%llu fault=%u words=",(unsigned long long)v.ordinal,(unsigned long long)v.ns,unsigned(v.kind),v.name?v.name:"unknown",(unsigned long long)v.queue,(unsigned long long)v.tick,(unsigned long long)v.object,(unsigned long long)v.generation,(unsigned long long)v.user,(unsigned long long)v.completed,v.fault);
 for(unsigned j=0;j<v.count && j<Words && n>0 && n<int(sizeof line)-24;++j)n+=std::snprintf(line+n,sizeof(line)-n,"%s%llx",j?",":"",(unsigned long long)v.words[j]);if(n>0 && n<int(sizeof line)-1){line[n++]='\n';output(n);}}
 lock.clear(std::memory_order_release);
 }
};
inline Trace trace;
}
