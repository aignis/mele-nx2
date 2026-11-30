#include "probe_core.h"
#include "probe_config.h"
#include <cassert>
#include <cstring>
#include <string>
#include <unistd.h>
using namespace Probe1382;
struct IO {
    std::string data;
    int mode{}, calls{}, syncs{};
    long Write(const char* s, size_t n) {
        ++calls;
        if(mode==1 && calls==1){errno=EINTR;return -1;}
        if(mode==2 && calls==2){errno=EIO;return -1;}
        if(mode==3)return 0;
        n=n>3?3:n; data.append(s,n);return n;
    }
    int Sync(){++syncs; if(mode==4){errno=EIO;return -1;}return 0;}
};
struct Ops {
    bool handles[Slots]{};
    int live{}, calls{}, freed{}, fail_at{3}, records{}, log_fail{-1}, repeat_fail_at{-1};
    bool admission_enabled{true}, log_failed{};
    int Allocate(size_t i){assert(admission_enabled && !log_failed); ++calls; if(live==(freed && repeat_fail_at>=0?repeat_fail_at:fail_at))return -2; assert(!handles[i]);handles[i]=true;++live;return 0;}
    void Free(size_t i){assert(handles[i] && i==size_t(live-1));handles[i]=false;--live;++freed;}
    bool Empty(){return live==0;}
    bool Record(const char*,size_t,int,const Result&){log_failed=records++==log_fail;return !log_failed;}
};
int main(){
    for(const char* s : {"", "0\n", "1\n", "1", "1\nextra", "true\n", "2\n"}) {
        FILE* f=tmpfile();assert(f);assert(fwrite(s,1,strlen(s),f)==strlen(s));rewind(f);
        bool valid{};bool on=Parse(f,valid);fclose(f);
        assert(valid==(std::string(s)=="0\n" || std::string(s)=="1\n"));assert(on==(std::string(s)=="1\n"));
    }
    char path[]="/tmp/t1382-cfg-XXXXXX";int fd=mkstemp(path);assert(fd>=0);assert(write(fd,"1\n",2)==2);close(fd);
    Freeze(path);assert(frozen && requested && cfg_valid);
    FILE* f=fopen(path,"wb");assert(f);assert(fwrite("0\n",1,2,f)==2);fclose(f);
    Freeze(path);assert(requested);unlink(path);
    for(int mode=0;mode<=4;++mode){IO io;io.mode=mode;auto ok=Durable(io,"abcdefgh",8);assert(ok==(mode<2));if(ok)assert(io.data=="abcdefgh" && io.syncs==1);}
    Ops normal;auto r=Run(normal);assert(r.first_failure && r.first_error==-2 && r.additional==3*Block && r.recovery && normal.freed==6 && normal.calls==8 && normal.Empty());
    Ops less;less.repeat_fail_at=2;r=Run(less);assert(!r.series_match && !r.recovery && less.Empty() && r.recovered==2*Block);
    Ops more;more.repeat_fail_at=4;r=Run(more);assert(!r.series_match && !r.recovery && more.Empty() && r.recovered==4*Block);
    Ops first;first.fail_at=0;r=Run(first);assert(r.first_failure && r.additional==0 && first.Empty() && first.calls==2);
    Ops bounded;bounded.fail_at=10;r=Run(bounded,2);assert(r.bounded && !r.first_failure && r.recovery && bounded.freed==4);
    // Inject a persistence error at every state. All acquired handles must be
    // freed; no subsequent allocator call is permitted after that error.
    for(int i=0;i<normal.records;++i){Ops x;x.log_fail=i;r=Run(x);assert(!r.durable && x.Empty());assert(x.freed<=x.calls);}
    puts("PASS short writes, EINTR, zero/error write, fsync failure, first failure, bounded table, complete cleanup, durable gating, full reuse");
}
