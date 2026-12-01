// SPDX-License-Identifier: GPL-2.0-or-later
#pragma once
#include <atomic>
#include <cstdint>
#include <thread>
namespace Graphics1537 {
enum Phase : unsigned { Running, Stopping, Partial, Ready, Closing, Destroyed };
enum Proof : unsigned { Writer=1, PM4=2, Scheduler=4, CacheIO=8, GPU=16, Pipelines=32, All=63 };
// One session. Controller and its resources outlive every pending operation.
class Gate {
 static constexpr uint64_t Closed=uint64_t{1}<<63;
 std::atomic<uint64_t> admission{0};
 std::atomic<unsigned> phase{Running}, proofs{0};
public:
 bool Enter(){auto n=admission.load();while(!(n&Closed)){if(admission.compare_exchange_weak(n,n+1))return true;}return false;}
 void Leave(){admission.fetch_sub(1);}
 bool Begin(){admission.fetch_or(Closed);unsigned expected=Running;return phase.compare_exchange_strong(expected,Stopping);}
 bool Idle()const{return admission.load()==Closed;}
 void Prove(unsigned bits){proofs.fetch_or(bits);}
 unsigned Proofs()const{return proofs.load();}
 void Fail(){admission.fetch_or(Closed);unsigned p=phase.load();while(p!=Destroyed && p!=Partial && !phase.compare_exchange_weak(p,Partial)){} }
 void Complete(){if(!Idle() || Proofs()!=All){Fail();return;}unsigned p=Stopping;phase.compare_exchange_strong(p,Ready);}
 unsigned Poll(bool expired=false){if(expired && phase.load()!=Destroyed)Fail();return phase.load();}
 bool CanDestroy()const{return phase.load()==Ready && Idle() && Proofs()==All;}
 bool CommitDestroy(){unsigned p=Ready;return phase.compare_exchange_strong(p,Closing);}
 void FinishDestroy(){unsigned p=Closing;phase.compare_exchange_strong(p,Destroyed);}
};
struct Lease {Gate& gate;bool admitted; explicit Lease(Gate& g):gate(g),admitted(g.Enter()){}~Lease(){if(admitted)gate.Leave();}explicit operator bool()const{return admitted;}};
// Exactly this ordering is used by production and directed tests. The supervisor
// never runs blocking joins/driver calls. Exceptions and late success stay PARTIAL.
template<class Hooks> void Stop(Gate& gate,Hooks&& h) noexcept {
 try {
  while(!gate.Idle()) std::this_thread::yield();
  h.writer();gate.Prove(Writer);
  h.drain(); // PM4 pending batches, priority completion barrier, GPU idle
  h.pm4();gate.Prove(PM4); // stop + wake + positive join before destruction
  h.scheduler();gate.Prove(Scheduler);
  h.pipelines();gate.Prove(Pipelines);
  h.cache();gate.Prove(CacheIO);
  h.gpu();gate.Prove(GPU); // independent successful driver idle result
  gate.Complete();
 }catch(...){gate.Fail();}
}
}
