// SPDX-License-Identifier: GPL-2.0-or-later
#include "t1259_publication.h"
#include <condition_variable>
#include <functional>
#include <mutex>
#include <queue>
#include <string>
#include <thread>
#include <vector>
#include <stdexcept>
#include <unistd.h>
#include <sys/wait.h>
using namespace std::chrono_literals;
std::mutex journal_mutex;
std::vector<std::string> journal;
bool fail_journal{};
extern "C" int lift_session_cpu_write(const char* p,unsigned long n) {
    if(fail_journal) return 0;
    std::lock_guard lock(journal_mutex); journal.emplace_back(p,n); return 1;
}
extern "C" void t33_fatal(const char* p,int) {
    // Child test must take the explicit timeout route, never report completion.
    if(std::string(p)=="witness_timeout") _exit(73);
    _exit(74);
}
void check(bool b) { if(!b) throw std::runtime_error("queue assertion failed"); }
// Same extraction discipline as PriorityPendingOpsThread: one consumer, mutex
// released before tick wait/callback. GPU completion supplied explicitly by test.
struct Scheduler {
    std::mutex mutex;
    std::condition_variable cv;
    std::queue<std::function<void()>> queue;
    bool submitted{},stop{};
    std::jthread worker{[this]{
        for(;;) {
            std::function<void()> op;
            { std::unique_lock lock(mutex); cv.wait(lock,[&]{return stop || (!queue.empty() && submitted);});
              if(stop) return; op=std::move(queue.front());queue.pop(); }
            if(T1259::enabled) T1259::Track(std::move(op),CurrentTick())(); else op();
        }
    }};
    unsigned long long CurrentTick() const {return 42;}
    template<class F> void DeferPriorityOperation(F f) {
        {std::lock_guard lock(mutex);queue.emplace(std::move(f));} cv.notify_one();
    }
    void Flush() { {std::lock_guard lock(mutex);submitted=true;}cv.notify_one(); }
    ~Scheduler() { {std::lock_guard lock(mutex);stop=true;}cv.notify_all();worker.join(); }
};
int main() {
    char path[]="/tmp/t1259-option-XXXXXX";const int fd=mkstemp(path);check(fd>=0);close(fd);
    auto config=[&](const char* text) {FILE* f=std::fopen(path,"wb");check(f);check(std::fwrite(text,1,2,f)==2);check(std::fclose(f)==0);};
    config("0\n");T1259::Freeze(path);check(!T1259::enabled);
    config("1\n");check(!T1259::enabled); // editing a file cannot change frozen option
    T1259::Freeze(path);check(T1259::enabled); // next backend creation
    config("x\n");
    const auto invalid=fork();check(invalid>=0);
    if(invalid==0) {T1259::Freeze(path);_exit(75);}
    int invalid_status{};check(waitpid(invalid,&invalid_status,0)==invalid);
    check(WIFEXITED(invalid_status) && WEXITSTATUS(invalid_status)==74);
    check(unlink(path)==0);T1259::Freeze(path);check(!T1259::enabled);
    T1259::enabled=true;
    {
        Scheduler s; std::atomic<unsigned> value{};
        s.DeferPriorityOperation([&]{check(value.fetch_add(1)==0);});
        check(value==0); // nothing executes until the existing Flush
        T1259::PostPublication(s,[&]{s.Flush();},[&]{check(value.fetch_add(1)==1);}); check(value==2);
    }
    {
        Scheduler s;std::binary_semaphore entered{0},release{0};std::atomic<bool> returned{},finished{};
        s.DeferPriorityOperation([&]{entered.release();release.acquire();returned=true;});
        s.Flush();entered.acquire(); // operation already extracted, queue empty
        auto w=T1259::EnqueueWitness(s);
        std::jthread waiter([&]{T1259::Wait(w,2s);finished=true;});
        std::this_thread::sleep_for(20ms);check(!finished && !returned);
        // Enqueue while worker is blocked proves neither callback nor wait owns mutex.
        s.DeferPriorityOperation([]{});
        release.release();waiter.join();check(finished && returned);
    }
    {
        T1259::enabled=false; Scheduler s;unsigned flushes{};
        T1259::AfterPublication(s,[&]{++flushes;});check(flushes==1 && s.queue.empty());
        T1259::PostPublication(s,[&]{++flushes;},[]{});
        check(flushes==2 && s.queue.size()==1); // original publication, no witness
        T1259::enabled=true;
    }
    // Never release the witness: explicit fatal route with no success return.
    const auto child=fork();check(child>=0);
    if(child==0) { auto w=std::make_shared<T1259::Witness>();T1259::Wait(w,5ms);_exit(75); }
    int status{};check(waitpid(child,&status,0)==child);check(WIFEXITED(status) && WEXITSTATUS(status)==73);
    const auto bad_journal=fork();check(bad_journal>=0);
    if(bad_journal==0) {fail_journal=true;T1259::Record("test",1,42);_exit(75);}
    check(waitpid(bad_journal,&status,0)==bad_journal);check(WIFEXITED(status) && WEXITSTATUS(status)==74);
    bool entry{},returned{},witness{};
    for(const auto& l:journal) {entry|=l.find("event=callback_enter")!=std::string::npos;returned|=l.find("event=callback_return")!=std::string::npos;witness|=l.find("event=witness_return")!=std::string::npos;}
    check(entry && returned && witness);
    std::puts("PASS FIFO, extracted callback, blocked callback, unlocked wait, OFF, explicit timeout, CPU journal/failure");
}
