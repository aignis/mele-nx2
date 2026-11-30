from pathlib import Path
import argparse,shutil,difflib,json,hashlib
ROOT=Path('/home/icasula/e3-t881-graphics72/out/t881/tree')
def rep(s,a,b):
 assert s.count(a)==1,(a,s.count(a));return s.replace(a,b)
def main():
 ap=argparse.ArgumentParser();ap.add_argument('--base',type=Path,required=True);ap.add_argument('--out',type=Path,required=True);a=ap.parse_args();a.out.mkdir(parents=True,exist_ok=False);src=a.out/'source';src.mkdir()
 names=['texture_cache.cpp','tile_manager.cpp','image.cpp']
 for n in names:shutil.copy2(a.base/'source'/n,src/n)
 for n in ['t249_oom_retry.h','t32_drain.h','video_core/texture_cache/tile_manager.h']:
  p=src/n;p.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(ROOT/n,p)
 shutil.copy2(Path(__file__).with_name('gc1403.h'),src/'gc1403.h')
 p=src/'tile_manager.cpp';s=p.read_text();start=s.index('        std::erase_if(scratch_pool');end=s.index('        result = vmaCreateBuffer',start);body=s[start:end];s=s[:start]+'        DiscardCompletedScratch();\n'+s[end:];s=s.replace('TileManager::ScratchBuffer TileManager::GetScratchBuffer', 'void TileManager::DiscardCompletedScratch() {\n'+body+'}\n\nTileManager::ScratchBuffer TileManager::GetScratchBuffer',1);p.write_text(s)
 p=src/'video_core/texture_cache/tile_manager.h';s=p.read_text();s=rep(s,'    ~TileManager();','    ~TileManager();\n    void DiscardCompletedScratch();');p.write_text(s)
 p=src/'texture_cache.cpp';s=p.read_text();s=rep(s,'        T249::EvictionScope recovery{[&] {','        T249::EvictionScope recovery{[&] {\n            tile_manager.DiscardCompletedScratch();');s=rep(s,'        }};\n        image_id = slot_images.insert','        }, [&] { tile_manager.DiscardCompletedScratch(); }};\n        image_id = slot_images.insert');p.write_text(s)
 p=src/'t249_oom_retry.h';s=p.read_text();s=rep(s,'inline thread_local bool retiring_old{};','inline thread_local std::function<void()> discard_completed;\ninline thread_local bool retiring_old{};');s=rep(s,' std::function<void()> previous;',' std::function<void()> previous, previous_completed;');s=rep(s,'explicit EvictionScope(std::function<void()> fn) : previous(std::move(evict_old)) { evict_old=std::move(fn); }','explicit EvictionScope(std::function<void()> fn, std::function<void()> completed = {}) : previous(std::move(evict_old)), previous_completed(std::move(discard_completed)) { evict_old=std::move(fn); discard_completed=std::move(completed); }');s=rep(s,'~EvictionScope() { evict_old=std::move(previous); }','~EvictionScope() { evict_old=std::move(previous); discard_completed=std::move(previous_completed); }');s=rep(s,'    scheduler->PopPendingOperations();','    scheduler->PopPendingOperations();\n    if (discard_completed) discard_completed();');s=rep(s,'    if (evict_old) {','    // Prioritize completed scratch and confirmed staging retirements.\n    if (discard_completed) discard_completed();\n    scheduler->PopPendingOperations();\n    if (evict_old) {');p.write_text(s)
 p=src/'texture_cache.cpp';s=p.read_text();s='#include "gc1403.h"\n#include "t514_budget_snapshot.h"\n'+s
 start=s.index('void TextureCache::GarbageCollectImages() {');end=s.index('\nvoid TextureCache::GarbageCollectSamplers()',start);body=s[start:end]
 old='    total_used_memory = T292::BlockBytes(instance.GetAllocator());\n    if (total_used_memory < T8::Diag::GcThreshold(trigger_gc_memory)) {\n        return;\n    }\n    std::scoped_lock lock{mutex};'
 new=r"""    std::scoped_lock lock{mutex};
    const auto mode=T8::Diag::Get(T8_DIAG_GC);
    T514BudgetSnapshot budget{};
    const auto read_budget=[&] {
        ASSERT_MSG(t514_budget_snapshot(1,sizeof(budget),&budget)==0 && budget.initialized,
                   "T1406 admission snapshot unavailable");
        total_used_memory=T292::BlockBytes(instance.GetAllocator());
    };
    read_budget();
    const auto all=Recovery1403::Compute(budget.total_limit,mode);
    const auto host=Recovery1403::Compute(budget.host_visible_limit,mode);
    const Recovery1403::Thresholds legacy{Recovery1403::Scale(trigger_gc_memory,mode),Recovery1403::Scale(pressure_gc_memory,mode),Recovery1403::Scale(critical_gc_memory,mode)};
    const auto levels=[&] {return Recovery1403::Classify(budget.total_committed,budget.host_visible_committed,total_used_memory,all,host,legacy);};
    static uint64_t logged_total{},logged_host{}; static unsigned logged_mode=~0u;
    if(logged_total!=budget.total_limit || logged_host!=budget.host_visible_limit || logged_mode!=mode){
        std::fprintf(stderr,"T1406_GC mode=%u total_limit=%llu host_limit=%llu total=%llu/%llu/%llu host=%llu/%llu/%llu legacy=%llu/%llu/%llu committed=%llu host_committed=%llu\n",mode,(unsigned long long)budget.total_limit,(unsigned long long)budget.host_visible_limit,(unsigned long long)all.trigger,(unsigned long long)all.pressure,(unsigned long long)all.critical,(unsigned long long)host.trigger,(unsigned long long)host.pressure,(unsigned long long)host.critical,(unsigned long long)legacy.trigger,(unsigned long long)legacy.pressure,(unsigned long long)legacy.critical,(unsigned long long)budget.total_committed,(unsigned long long)budget.host_visible_committed);
        logged_total=budget.total_limit;logged_host=budget.host_visible_limit;logged_mode=mode;
    }
    if(!levels().trigger)return;
    if(levels().host_pressure){tile_manager.DiscardCompletedScratch();scheduler.PopPendingOperations();read_budget();}
"""
 assert old in body;body=body.replace(old,new)
 body=body.replace('total_used_memory >= T8::Diag::GcThreshold(pressure_gc_memory)','levels().pressure').replace('total_used_memory >= T8::Diag::GcThreshold(critical_gc_memory)','levels().critical').replace('total_used_memory < T8::Diag::GcThreshold(critical_gc_memory)','!levels().critical').replace('total_used_memory < T8::Diag::GcThreshold(pressure_gc_memory)','!levels().pressure')
 body=body.replace('        total_used_memory = T292::BlockBytes(instance.GetAllocator());','        read_budget();')
 s=s[:start]+body+s[end:];p.write_text(s)
 shutil.copy2('/mnt/v/masseffect/me1-sw2/out/t1402-admission-interface/t514_budget_snapshot.h',src/'t514_budget_snapshot.h')
 patches=[]
 for p in sorted(src.rglob('*')):
  if not p.is_file() or p.name in ['gc1403.h','t514_budget_snapshot.h']:continue
  n=str(p.relative_to(src));old=(a.base/'source'/n) if n in names else ROOT/n
  patches.extend(difflib.unified_diff(old.read_text().splitlines(True),p.read_text().splitlines(True),fromfile='a/'+n,tofile='b/'+n))
 (a.out/'delta.patch').write_text(''.join(patches))
 (a.out/'receipt.json').write_text(json.dumps({str(p.relative_to(src)):hashlib.sha256(p.read_bytes()).hexdigest() for p in src.rglob('*') if p.is_file()},indent=2))
if __name__=='__main__':main()
