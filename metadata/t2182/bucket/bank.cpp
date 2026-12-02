#include <algorithm>

#include <array>
#include <limits>
#include <compare>
#include <cstdlib>
#include <new>
#include <boost/container/small_vector.hpp>
#include "common/types.h"
namespace Common { struct SlotId {
    static constexpr u32 INVALID_INDEX = std::numeric_limits<u32>::max();

    SlotId() noexcept = default;
    constexpr SlotId(u32 index) noexcept : index(index) {}

    constexpr auto operator<=>(const SlotId&) const noexcept = default;

    constexpr explicit operator bool() const noexcept {
        return index != INVALID_INDEX;
    }

    u32 index = INVALID_INDEX;
};
 }
using ImageId=Common::SlotId;
#include "video_core/multi_level_page_table.h"
using VideoCore::MultiLevelPageTable;
struct Meter {size_t live=0,peak=0,count=0,peak_count=0,total=0;};Meter meter;bool tracking=false;
struct alignas(std::max_align_t) Header {size_t size;bool counted;};
void* operator new(size_t n){auto* h=(Header*)std::malloc(sizeof(Header)+n);if(!h)throw std::bad_alloc();h->size=n;h->counted=tracking;if(tracking){meter.live+=n;meter.peak=std::max(meter.peak,meter.live);++meter.count;++meter.total;meter.peak_count=std::max(meter.peak_count,meter.count);}return h+1;}
void operator delete(void* p)noexcept{if(!p)return;auto* h=(Header*)p-1;if(h->counted){meter.live-=h->size;--meter.count;}std::free(h);}
void* operator new[](size_t n){return ::operator new(n);}void operator delete[](void* p)noexcept{::operator delete(p);}void operator delete(void* p,size_t)noexcept{::operator delete(p);}void operator delete[](void* p,size_t)noexcept{::operator delete(p);}

#include <algorithm>
#include <cassert>
#include <cstdint>
#include <iostream>
#include <map>
#include <type_traits>
#include <vector>


namespace ImageFlagBits {constexpr unsigned Registered=1,Picked=128;}
namespace T31 {int registered=0;} namespace T32 {u64 image_bytes=0;}
namespace Common {u64 AlignUp(u64 n,u64 a){return (n+a-1)&~(a-1);}}
bool True(unsigned n){return n!=0;}bool False(unsigned n){return n==0;}
#define ASSERT_MSG(cond,...) assert(cond)
#define UNREACHABLE_MSG(...) assert(false)
struct Image {struct Info {u64 guest_address,guest_size;}info;unsigned flags=0;size_t lru_id=0;bool Overlaps(u64 a,size_t n){return a<info.guest_address+info.guest_size&&info.guest_address<a+n;}};
struct Slots {std::vector<Image> values;int reads=0;Image& operator[](ImageId i){++reads;return values.at(i.index);}};
struct Lru {size_t Insert(ImageId id,u64){return id.index;}void Free(size_t){}};
struct Cache {
    using ImageIds = boost::container::small_vector<ImageId, 16>;

    struct BucketEntry {
        VAddr address;
        u64 size;
        ImageId id;

        bool Overlaps(VAddr addr, size_t length) const {
            return addr < address + size && address < addr + length;
        }
    };
    using ImageEntries = boost::container::small_vector<BucketEntry, 16>;

    struct Traits {
        using Entry = ImageEntries;
        static constexpr size_t AddressSpaceBits = 40;
        static constexpr size_t FirstLevelBits = 10;
        static constexpr size_t PageBits = 20;
    };
    using PageTable = MultiLevelPageTable<Traits>;
Slots slot_images;PageTable page_table;Lru lru_cache;u64 total_used_memory=0,gc_tick=0;static constexpr unsigned PageShift=20;
    template <bool MatchAddress = false, typename Func>
    void ForEachImageInRegion(VAddr cpu_addr, size_t size, Func&& func) {
        using FuncReturn = typename std::invoke_result<Func, ImageId, Image&>::type;
        static constexpr bool BOOL_BREAK = std::is_same_v<FuncReturn, bool>;
        // #5219: each registered image occurs once per covered page. Visit it only
        // in its first queried bucket, without shared per-image traversal state.
        const u64 first_page = cpu_addr >> Traits::PageBits;
        ForEachPage(cpu_addr, MatchAddress ? 1 : size, [this, first_page, cpu_addr, size, func](u64 page) {
            const auto it = page_table.find(page);
            if (it == nullptr) {
                if constexpr (BOOL_BREAK) {
                    return false;
                } else {
                    return;
                }
            }
            for (const BucketEntry& entry : *it) {
                const u64 base_page = entry.address >> Traits::PageBits;
                if (page != std::max(first_page, base_page)) {
                    continue;
                }
                if constexpr (MatchAddress) {
                    if (entry.address != cpu_addr) {
                        continue;
                    }
                }
                if (!entry.Overlaps(cpu_addr, size)) {
                    continue;
                }
                const ImageId image_id = entry.id;
                Image& image = slot_images[image_id];
                if constexpr (BOOL_BREAK) {
                    if (func(image_id, image)) {
                        return true;
                    }
                } else {
                    func(image_id, image);
                }
            }
            if constexpr (BOOL_BREAK) {
                return false;
            }
        });
    }

public:
    /// Iterate over all page indices in a range
    template <typename Func>
    static void ForEachPage(PAddr addr, size_t size, Func&& func) {
        static constexpr bool RETURNS_BOOL = std::is_same_v<std::invoke_result_t<Func, u64>, bool>;
        const u64 page_end = (addr + size - 1) >> Traits::PageBits;
        for (u64 page = addr >> Traits::PageBits; page <= page_end; ++page) {
            if constexpr (RETURNS_BOOL) {
                if (func(page)) {
                    break;
                }
            } else {
                func(page);
            }
        }
    }

void RegisterImage(ImageId image_id) {
    ++T31::registered;
    Image& image = slot_images[image_id];
    ASSERT_MSG(False(image.flags & ImageFlagBits::Registered),
               "Trying to register an already registered image");
    image.flags |= ImageFlagBits::Registered;
    total_used_memory += Common::AlignUp(image.info.guest_size, 1024);
    T32::image_bytes += Common::AlignUp(image.info.guest_size,1024);
    image.lru_id = lru_cache.Insert(image_id, gc_tick);
    const BucketEntry entry{image.info.guest_address, image.info.guest_size, image_id};
    ForEachPage(entry.address, entry.size,
                [this, entry](u64 page) { page_table[page].push_back(entry); });
}
void UnregisterImage(ImageId image_id) {
    --T31::registered;
    Image& image = slot_images[image_id];
    ASSERT_MSG(True(image.flags & ImageFlagBits::Registered),
               "Trying to unregister an already unregistered image");
    image.flags &= ~ImageFlagBits::Registered;
    lru_cache.Free(image.lru_id);
    total_used_memory -= Common::AlignUp(image.info.guest_size, 1024);
    T32::image_bytes -= Common::AlignUp(image.info.guest_size,1024);
    ForEachPage(image.info.guest_address, image.info.guest_size, [this, image_id](u64 page) {
        const auto page_it = page_table.find(page);
        if (page_it == nullptr) {
            UNREACHABLE_MSG("Unregistering unregistered page=0x{:x}", page << PageShift);
            return;
        }
        auto& image_ids = *page_it;
        const auto vector_it = std::ranges::find(image_ids, image_id, &BucketEntry::id);
        if (vector_it == image_ids.end()) {
            ASSERT_MSG(false, "Unregistering unregistered image in page=0x{:x}", page << PageShift);
            return;
        }
        image_ids.erase(vector_it);
    });
}
};


struct Snapshot {const char* stage;Meter m;size_t entries,payload,capacity;};
int main(){constexpr u64 P=1<<20,H=(1ULL<<36)+3;std::array<Snapshot,6> snaps;size_t k=0;
std::vector<Image> prepared={{{H,2*P+17}},{{H+19,3}},{{H+4*P,11}}};
// Add a dense bucket to cross the real small_vector inline threshold (16).
for(int i=0;i<40;++i)prepared.push_back({{H+8*P+u64(i)*32,7}});
size_t callbacks=0;u64 checksum=0;tracking=true;
{
Cache c;c.slot_images.values=std::move(prepared);
auto snapshot=[&](const char* label){size_t entries=0,capacity=0;for(size_t p=0;p<(1<<20);++p)if(auto* e=c.page_table.find(p)){entries+=e->size();capacity+=e->capacity();}snaps[k++]={label,meter,entries,entries*sizeof(typename Cache::Traits::Entry::value_type),capacity*sizeof(typename Cache::Traits::Entry::value_type)};};
snapshot("constructed");
for(u32 i=0;i<c.slot_images.values.size();++i)c.RegisterImage(ImageId{i});snapshot("registered");
for(int repeat=0;repeat<32;++repeat)for(auto [a,n]:std::array<std::pair<u64,u64>,5>{{{H,3*P},{H+4*P,20},{H+4*P+1,1},{H+19,2},{H+8*P,2*P}}})c.ForEachImageInRegion(a,n,[&](ImageId id,Image&){++callbacks;checksum=checksum*31+id.index;});
snapshot("queried");
c.UnregisterImage(ImageId{0});c.slot_images.values[0].info={H+4*P+2,7};c.RegisterImage(ImageId{0});snapshot("reused_id");
for(u32 i=0;i<c.slot_images.values.size();++i)c.UnregisterImage(ImageId{i});snapshot("unregistered");
}
tracking=false;snaps[k++]={"destroyed",meter,0,0,0};
std::cout<<"{\"sizeof_id\":"<<sizeof(ImageId)<<",\"sizeof_element\":"<<sizeof(typename Cache::Traits::Entry::value_type)<<",\"sizeof_bucket\":"<<sizeof(Cache::Traits::Entry)<<",\"sizeof_table\":"<<sizeof(Cache::PageTable)<<",\"callbacks\":"<<callbacks<<",\"checksum\":"<<checksum<<",\"snapshots\":[";
for(size_t i=0;i<k;++i){auto& s=snaps[i];if(i)std::cout<<',';std::cout<<"{\"stage\":\""<<s.stage<<"\",\"live_requested_bytes\":"<<s.m.live<<",\"peak_requested_bytes\":"<<s.m.peak<<",\"live_allocations\":"<<s.m.count<<",\"peak_allocations\":"<<s.m.peak_count<<",\"total_allocations\":"<<s.m.total<<",\"entries\":"<<s.entries<<",\"payload_bytes\":"<<s.payload<<",\"capacity_payload_bytes\":"<<s.capacity<<'}';}std::cout<<"]}\n";
}
