"""Real VMA bank: baseline >512, quota exhaustion after omissions, all omitted."""
import os,runpy,sys
from pathlib import Path

def augment_test(text):
 anchor='    liverpool.SendCommand<true>([&] {'
 test="""    if (const char *mode=std::getenv("T8_GC_LRU_MODE")) {
        liverpool.SendCommand<true>([&] {
            const bool quota=std::strcmp(mode,"quota")==0;
            for (unsigned i=0;i<640;i++) {
                const VAddr a=kArenaBase+u64(i)*kQBuf;
                std::memset(reinterpret_cast<void*>(a),0x51,kQBuf);
                auto [buffer,off]=buffer_cache.ObtainBuffer(a,kQBuf,!quota || i<64);
                check(buffer!=nullptr,"LRU test allocation");
            }
            buffer_cache.RunGarbageCollector();
            LiftGcSubmitSample sample{};
            check(lift_vc_gc_submit_snapshot(&sample)==1,"LRU sample");
            check(sample.evicted_count==(quota?64:0),"LRU quota");
            check(sample.omitted_count==(quota?64:512),"LRU omissions");
            check(buffer_cache.IsRegionRegistered(kArenaBase+u64(639)*kQBuf,kQBuf),"beyond guard untouched");
        });
        check(lift_session_trace_flush(0,1)==LIFT_TRACE_OK,"LRU final flush");
        std::fprintf(stderr,"T8_LRU_BANK_PASS mode=%s\\n",mode);
        std::_Exit(0);
    }
"""
 assert text.count(anchor)==1
 return text.replace(anchor,test+anchor)

if __name__=='__main__':
 os.environ['T8_LRU_STOP_TEST']='1'
 runpy.run_path(str(Path(__file__).with_name('t8_gc_submit_test.py')),run_name='__main__')
