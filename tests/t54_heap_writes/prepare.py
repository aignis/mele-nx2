from pathlib import Path
import importlib.util
root=Path(__file__).resolve().parents[2]
spec=importlib.util.spec_from_file_location('t51_prepare',root/'tests/t51_fios_publication/prepare.py');mod=importlib.util.module_from_spec(spec);spec.loader.exec_module(mod)
def libc_source(raw):
 s=mod.generate(root,raw)
 # Use the production AArch64 heap geometry also in the x86 Vulkan bank.
 s=s.replace('#define HEAP_OFF   0x03800000u','#define HEAP_OFF   0x10000000u').replace('#define HEAP_END   0x05000000u','#define HEAP_END   0x40000000u')
 return s+'\nint t54_bare_try_lock(void){int ok=lift_mutex_try_lock(&alloc_lock);if(ok)lift_mutex_unlock(&alloc_lock);return ok;}\nuint64_t t54_bare_top(void){return heap_next;}\n'
def core_source(raw):
 return raw+'\nint t54_core_try_lock(void){int ok=lift_mutex_try_lock(&g_heap_lock);if(ok)lift_mutex_unlock(&g_heap_lock);return ok;}\nint t54_core_check(void){return lift_heap_check(&g_heap);}\nuint64_t t54_core_top(void){return g_heap.top;}\n'
model_names={
 'guest':'t54_model_guest','lift_tier2_counts':'t54_model_tier2_counts','lift_heap_stats_on':'t54_model_stats_on','lift_heap_enabled':'t54_model_enabled','lift_heap_dispatch':'t54_model_dispatch','lift_heap_observe':'t54_model_observe','lift_heap_top':'t54_model_published_top','lift_fast_heap_malloc':'t54_model_fast_malloc','lift_fast_heap_free':'t54_model_fast_free','lift_fast_heap_calloc':'t54_model_fast_calloc','lift_fast_heap_realloc':'t54_model_fast_realloc',
 'hle_dispatch':'t54_model_hle_dispatch','hle_dispatch_frame':'t54_model_hle_dispatch_frame','hle_guard_hits':'t54_model_guard_hits','me1_direct_top':'t54_model_direct_top','me1_equeue_signal':'t54_model_equeue_signal','me1_equeue_signal_flip':'t54_model_equeue_flip','me1_heap_top':'t54_model_heap_top','me1_pad_get_buttons':'t54_model_pad_get','me1_pad_set_buttons':'t54_model_pad_set','me1_unimpl_count':'t54_model_unimpl_count','me1_unimpl_last':'t54_model_unimpl_last','me1_vo_flip_rate':'t54_model_flip_rate','t51_try_fios_lock':'t54_model_try_fios',
 't54_bare_try_lock':'t54_model_bare_try_lock','t54_bare_top':'t54_model_bare_top','t54_core_try_lock':'t54_model_core_try_lock','t54_core_check':'t54_model_core_check','t54_core_top':'t54_model_core_top'}
def model_flags():return ['-D'+a+'='+b for a,b in model_names.items()]
