#include "t1132_persist.h"
#include "t1076_breadcrumbs.h"
#include "lift_session.h"
#include <cassert>
#include <fcntl.h>
#include <fstream>
#include <map>
#include <string>
#include <sys/wait.h>
#include <unistd.h>

extern "C" void test_sinks(int,int);
constexpr size_t capacity = 65536 + T1076::WindowRows * 704;
static_assert(capacity == 155648);
static char storage[T1132::HeaderSpace + capacity];
static T1076::Recorder recorder;

static std::string window() {
    T1076::Marker marker{};
    recorder.Attach(&marker, 1);
    for (unsigned i=0; i<T1076::WindowRows; ++i) {
        T1076::Op op{};
        op.kind = T1076::KindDispatch;
        op.cs = T1125::Target;
        op.submit = 31645;
        op.queue = ~0ull;
        op.nres = T1076::MaxRes;
        for (auto& r:op.res) r = {~0ull-i,~0ull-i,~0ull-i};
        uint32_t seq;
        assert(recorder.Record(op,i,seq));
    }
    std::string text = "T1125_ISOLATION ordinal=123 phase=drain_target cs=d0b46c74\n";
    T1076::Dump(recorder,[&](const char* p,int n){text.append(p,n);});
    assert(text.size()>65536 && text.find("role=window id=1:128 ")!=text.npos);
    return text;
}

static std::string readfile(const char* name) {
    std::ifstream f(name,std::ios::binary);
    return {std::istreambuf_iterator<char>(f),{}};
}

// Inject a short primary write followed by ENOSPC, or a primary fsync
// failure. Fallback and subsequent records still go through real POSIX I/O.
static int partial_fd=-1, sync_fd=-1;
static bool wrote_prefix;
extern "C" ssize_t __real_write(int,const void*,size_t);
extern "C" int __real_fsync(int);
extern "C" ssize_t __wrap_write(int fd,const void* data,size_t size) {
    if(fd==partial_fd) {
        if(!wrote_prefix) {wrote_prefix=true; return __real_write(fd,data,100);}
        partial_fd=-1;
        errno=ENOSPC;
        return -1;
    }
    return __real_write(fd,data,size);
}
extern "C" int __wrap_fsync(int fd) {
    if(fd==sync_fd) {sync_fd=-1; errno=EIO; return -1;}
    return __real_fsync(fd);
}
enum Sink { Primary, Backup, Mixed, Partial, SyncFail };
static void batch_test(const std::string& text, Sink mode) {
    int primary = open("primary",O_CREAT|O_TRUNC|O_WRONLY|O_APPEND,0600);
    int backup = open("backup",O_CREAT|O_TRUNC|O_WRONLY|O_APPEND,0600);
    int full = open("/dev/full",O_WRONLY);
    assert(primary>=0 && backup>=0 && full>=0);
    test_sinks(primary,backup);
    assert(!lift_session_fatal_write(storage,65537));
    size_t calls=0;
    memcpy(storage+T1132::HeaderSpace,text.data(),text.size());
    assert(T1132::Flush(storage,text.size(),[&](const char* p,size_t n){
        assert(n<=65536);
        bool fail = mode==Backup || (mode==Mixed && calls==1);
        test_sinks(fail ? full : primary,backup);
        if(mode==Partial && calls==1) {partial_fd=primary; wrote_prefix=false;}
        if(mode==SyncFail && calls==1) sync_fd=primary;
        ++calls;
        return lift_session_fatal_write(p,n);
    }));
    close(primary); close(backup); close(full);
    auto a=readfile("primary"), b=readfile("backup");
    if(mode==Primary) assert(b.empty());
    if(mode==Backup) assert(a.empty());
    if(mode>=Mixed) assert(!a.empty() && !b.empty());
    if(text.size()<=65536) { assert(calls==1 && a+b==text); return; }
    std::map<size_t,std::string> parts;
    for(const auto* file:{&a,&b}) {
        size_t pos=0;
        while((pos=file->find("T1132_CHUNK ",pos))!=std::string::npos) {
            size_t offset,bytes,total;
            unsigned checksum;
            assert(sscanf(file->c_str()+pos,"T1132_CHUNK offset=%zu bytes=%zu total=%zu fnv1a32=%x",
                          &offset,&bytes,&total,&checksum)==4 && total==text.size());
            pos=file->find('\n',pos)+1;
            assert(pos && bytes);
            const auto next=file->find("T1132_CHUNK ",pos);
            const auto available=(next==std::string::npos ? file->size() : next)-pos;
            if(available>=bytes && T1132::Checksum(file->data()+pos,bytes)==checksum) {
                assert((*file)[pos+bytes-1]=='\n');
                auto record=file->substr(pos,bytes);
                const auto [it,inserted]=parts.emplace(offset,record);
                assert(inserted || (mode==SyncFail && it->second==record));
            } else assert(mode==Partial);
            if(next==std::string::npos) break;
            pos=next;
        }
    }
    std::string joined;
    for(const auto& [offset,payload]:parts) {assert(offset==joined.size()); joined+=payload;}
    assert(joined==text && parts.size()==calls);
}

static void interrupted_wait(bool backup, unsigned stop) {
    int p=open(backup?"/dev/full":"phase",O_WRONLY|(backup?0:O_CREAT|O_TRUNC),0600);
    int e=open("emergency",O_WRONLY|O_CREAT|O_TRUNC,0600);
    assert(p>=0 && e>=0);
    pid_t child=fork();
    assert(child>=0);
    if(!child) {
        test_sinks(p,e);
        unsigned calls=0;
        T1125::Dispatch(true,[&] {
            T1132::CheckpointAndFinish(lift_session_fatal_write,[&] {
                if(++calls==stop) _exit(17); // no fatal callback or post-wait code
            });
        },[] {});
        _exit(1);
    }
    int status;
    assert(waitpid(child,&status,0)==child && WIFEXITED(status) && WEXITSTATUS(status)==17);
    close(p); close(e);
    auto saved=readfile(backup?"emergency":"phase");
    std::string expected="T1132_BEFORE_FINISH ordinal=1 phase=drain_previous cs=d0b46c74\n";
    if(stop==2) expected+="T1132_BEFORE_FINISH ordinal=1 phase=drain_target cs=d0b46c74\n";
    assert(saved==expected);
}

int main() {
    const auto real=window();
    auto maximum=real;
    while(maximum.size()<capacity) {
        const size_t n=std::min<size_t>(640,capacity-maximum.size());
        maximum.append(n-1,'x'); maximum+='\n';
    }
    for(auto mode:{Primary,Backup}) {
        batch_test(std::string(65535,'x')+"\n",mode);
        batch_test(real,mode);
        batch_test(maximum,mode);
        for(unsigned phase:{1u,2u}) interrupted_wait(mode==Backup,phase);
    }
    for(auto mode:{Mixed,Partial,SyncFail}) batch_test(maximum,mode);
    printf("PASS real ring %zu bytes / 128 rows; limit 65536; maximum %zu; primary, fallback, mixed, short write, fsync failure; four interrupted waits\n",real.size(),maximum.size());
}
