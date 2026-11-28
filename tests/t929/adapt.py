"""Symmetric, diagnostic-only source overlay. Leaves input snapshots untouched."""
import argparse,hashlib,json,subprocess
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
def replace(s,old,new,n=1):
 assert s.count(old)==n,(old[:100],s.count(old),n)
 return s.replace(old,new)
def adapt(source,out,observer):
 out.mkdir(parents=True,exist_ok=False)
 def put(rel,s):
  f=out/rel;f.parent.mkdir(parents=True,exist_ok=True);f.write_text(s)
 s=(source/'runtime/switch/source/lift_dispatch.c').read_text()
 # The outer activation owns the resolved name across callbacks/cache replacement.
 s=replace(s,'#include "import_map.h"','#include "import_map.h"\n#include "lift_hle_counts_impl.h"')
 s=s.replace('host_shim_hit_inner(const void *shim, uint64_t site, LiftHleCall *call)', 'host_shim_hit_inner(const void *shim, uint64_t site, LiftHleCall *call, const char **observed_name)')
 s=replace(s,'    lift_hle_enter();\n    host_shim_hit_inner(shim, site, call);\n    lift_hle_leave();', """    LiftHleCountScope counted;
    const char *observed_name=0;
    lift_hle_counts_enter((uint64_t)(uintptr_t)shim,site,0,LHC_GENERAL,&counted);
    lift_hle_enter();
    host_shim_hit_inner(shim, site, call, &observed_name);
    if(observed_name) t929_hle_after(observed_name,call->args,call->result.value);
    lift_hle_leave();
    lift_hle_counts_leave(&counted);""")
 # Declarations before both functions; definitions are linked only in this overlay.
 s=replace(s,'extern void lift_hle_enter(void);','extern void t929_hle_before(const char *,const uint64_t *);\nextern void t929_hle_after(const char *,const uint64_t *,uint64_t);\nextern void lift_hle_enter(void);')
 s=replace(s,'    if (nc_site[h] == site && nc_shim[h] == shim)', '    int count_cache_hit=(nc_site[h] == site && nc_shim[h] == shim);\n    if (count_cache_hit)')
 # Enter the common observer after all activation-local cached fields were copied.
 needle='    unsigned calls = __atomic_add_fetch(&lift_hle_calls, 1, __ATOMIC_RELAXED);'
 s=replace(s,needle,"""    lift_hle_counts_name(name,count_cache_hit);
    *observed_name=name;
    if(name)t929_hle_before(name,A);
"""+needle)
 if 'hle_dispatch_indexed(&hle_import,A,&call->result)' in s:
  s=replace(s,'else if (hle_import.index) call->result.value = hle_dispatch_indexed(&hle_import,A,&call->result);','else if (hle_import.index) { lift_hle_counts_route(1); call->result.value = hle_dispatch_indexed(&hle_import,A,&call->result); }')
 s=replace(s,'else call->result.value = hle_dispatch_frame(name, A, &call->result);','else { lift_hle_counts_route(0); call->result.value = hle_dispatch_frame(name, A, &call->result); }')
 put('runtime/switch/source/lift_dispatch.c',s)
 # Same comparison hooks, no service-enter counter: bridge and fast entries own counts.
 s=(source/'runtime/bare/libc_shims.c').read_text()
 s=replace(s,'#include "hle_call.h"','#include "hle_call.h"\n#include "hle_counts.h"')
 s=replace(s,'    return *a == *b;','    int match=*a == *b;lift_hle_counts_compare(0,match);return match;')
 s=replace(s,' const char *cached=__atomic_load_n(slot,__ATOMIC_ACQUIRE);',' const char *cached=__atomic_load_n(slot,__ATOMIC_ACQUIRE);\n lift_hle_counts_pointer(name==cached);')
 s=replace(s,'        if (*a++ != *b++) return 0;','        if (*a++ != *b++) {lift_hle_counts_compare(1,0);return 0;}')
 s=replace(s,'static int str_pref(const char *a, const char *b) {\n    while (*b) {\n        if (*a++ != *b++) {lift_hle_counts_compare(1,0);return 0;}\n    }\n    return 1;','static int str_pref(const char *a, const char *b) {\n    while (*b) {\n        if (*a++ != *b++) {lift_hle_counts_compare(1,0);return 0;}\n    }\n    lift_hle_counts_compare(1,1);return 1;')
 # Classification and selection phases preserve nested activation state.
 for signature in ['void hle_import_resolve(const char *name,HleImportDescriptor *d) {','uint64_t hle_dispatch_frame(const char *name,const uint64_t *args,LiftHleResult *result) {']:
  if signature in s:
   # Resolve has an early null return; no phase change there, comparisons stay NONE.
   if signature.startswith('uint64_t'):s=replace(s,signature,signature+'\n unsigned count_phase=lift_hle_counts_phase(LHC_CLASSIFY);')
 # Each actual body invocation switches phase locally, restored before returning.
 import re
 pattern=r'( uint64_t value=hle_dispatch_body\([^;]+;)'
 s,n=re.subn(pattern,r' lift_hle_counts_phase(LHC_SELECT);\n\1\n lift_hle_counts_phase(count_phase);',s)
 assert n in [2,3],n
 # same() and indexed() also require a saved phase, no extra counter scope.
 sig='static uint64_t hle_dispatch_same(HleServiceActivation *activation,const char *name,const uint64_t *args) {'
 s=replace(s,sig,sig+'\n unsigned count_phase=lift_hle_counts_phase(LHC_CLASSIFY);')
 # same fallback restores phase around its call, including nested classification.
 s=replace(s,' return hle_dispatch_frame(name,args,&result);',' lift_hle_counts_phase(count_phase);\n return hle_dispatch_frame(name,args,&result);')
 sig='uint64_t hle_dispatch_indexed(const HleImportDescriptor *d,const uint64_t *args,LiftHleResult *result) {'
 if sig in s:
  s=replace(s,' const char *name=d->name;',' unsigned count_phase=lift_hle_counts_phase(LHC_CLASSIFY);\n const char *name=d->name;')
 put('runtime/bare/libc_shims.c',s)
 for rel in ['runtime/bare/hle_counts.h','scripts/gen_fast_trampoline.py','runtime/switch/source/lift_hle_counts.h','runtime/switch/source/lift_hle_counts_impl.h']:
  put(rel,(ROOT/rel).read_text())
 # Append dispatch counters; GENERAL/FAST retain T923 wire meaning.
 f=out/'runtime/switch/source/lift_hle_counts.h';s=f.read_text().replace('uint64_t pointer_hit,pointer_miss;','uint64_t pointer_hit,pointer_miss,indexed,dispatch_fallback;').replace('void lift_hle_counts_fast(', 'void lift_hle_counts_route(int indexed);\nvoid lift_hle_counts_fast(').replace('#define lift_hle_counts_pointer(h)', '#define lift_hle_counts_route(i) ((void)0)\n#define lift_hle_counts_pointer(h)');f.write_text(s)
 f=out/'runtime/switch/source/lift_hle_counts_impl.h';s=f.read_text();s=s.replace('void lift_hle_counts_pointer(int hit) {','void lift_hle_counts_route(int indexed) {\n if(!lhc_main()||!lhc_on||!lhc_row)return;\n if(indexed)++lhc_row->indexed;else ++lhc_row->dispatch_fallback;\n}\nvoid lift_hle_counts_pointer(int hit) {');f.write_text(s)
 # Move the existing T84 observation, roles, hash updates to common bridge hooks.
 s=observer.read_text();start=s.index('uint64_t __wrap_hle_dispatch_frame(');end=s.index('extern int __real_pthread_mutex_lock',start)
 s=s[:start]+"""void t929_hle_before(const char*n,const uint64_t*a){
 int lock=n&&(strstr(n,"Mutex")||strstr(n,"mutex")||strstr(n,"Rwlock"));
 perturb(lock?"guest_lock_enter":"hle_enter");
 extern void t886_before(const char*,const uint64_t*);t886_before(n,a);
}
void t929_hle_after(const char*n,const uint64_t*a,uint64_t v){
 extern void t886_after(const char*,const uint64_t*,uint64_t);t886_after(n,a,v);
 int lock=n&&(strstr(n,"Mutex")||strstr(n,"mutex")||strstr(n,"Rwlock"));
 perturb(lock?"guest_lock_leave":"hle_leave");
}
"""+s[end:]
 put('tests/t929/observe.c',s)
 for rel in ['tests/t929/collector.h','tests/t929/diagnostic.c']:put(rel,(ROOT/rel).read_text())
 files={str(f.relative_to(out)):hashlib.sha256(f.read_bytes()).hexdigest() for f in out.rglob('*') if f.is_file()}
 (out/'overlay.json').write_text(json.dumps(dict(files=files,source=str(source),scope='diagnostic-only; no optimization; shared hooks both variants'),indent=2)+'\n')
 return files
if __name__=='__main__':
 a=argparse.ArgumentParser();a.add_argument('--source-project',type=Path,required=True);a.add_argument('--observer',type=Path,required=True);a.add_argument('--output',type=Path,required=True);v=a.parse_args();adapt(v.source_project,v.output,v.observer)
