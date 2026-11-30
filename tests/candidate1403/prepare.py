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
 p=src/'t249_oom_retry.h';s=p.read_text();s=rep(s,'inline thread_local bool retiring_old{};','inline thread_local std::function<void()> discard_completed;\ninline thread_local bool retiring_old{};');s=rep(s,' std::function<void()> previous;',' std::function<void()> previous, previous_completed;');s=rep(s,'explicit EvictionScope(std::function<void()> fn) : previous(std::move(evict_old)) { evict_old=std::move(fn); }','explicit EvictionScope(std::function<void()> fn, std::function<void()> completed = {}) : previous(std::move(evict_old)), previous_completed(std::move(discard_completed)) { evict_old=std::move(fn); discard_completed=std::move(completed); }');s=rep(s,'~EvictionScope() { evict_old=std::move(previous); }','~EvictionScope() { evict_old=std::move(previous); discard_completed=std::move(previous_completed); }');s=rep(s,'    scheduler->PopPendingOperations();','    scheduler->PopPendingOperations();\n    if (discard_completed) discard_completed();');p.write_text(s)
 patches=[]
 for p in sorted(src.rglob('*')):
  if not p.is_file() or p.name=='gc1403.h':continue
  n=str(p.relative_to(src));old=(a.base/'source'/n) if n in names else ROOT/n
  patches.extend(difflib.unified_diff(old.read_text().splitlines(True),p.read_text().splitlines(True),fromfile='a/'+n,tofile='b/'+n))
 (a.out/'delta.patch').write_text(''.join(patches))
 (a.out/'receipt.json').write_text(json.dumps({str(p.relative_to(src)):hashlib.sha256(p.read_bytes()).hexdigest() for p in src.rglob('*') if p.is_file()},indent=2))
if __name__=='__main__':main()
