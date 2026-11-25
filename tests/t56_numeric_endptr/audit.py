from pathlib import Path
import json,re,hashlib,subprocess,sys
r=Path(__file__).resolve().parents[2];o=Path(sys.argv[1]);o.mkdir(parents=True,exist_ok=True)
def sha(b):return hashlib.sha256(b).hexdigest()
def original(name):return subprocess.check_output(['git','-C',str(r),'show','1eba7292:'+name]).decode()
s=(r/'runtime/bare/libc_shims.c').read_text();m=(r/'runtime/bare/libm_shims.c').read_text();old_s=original('runtime/bare/libc_shims.c');old_m=original('runtime/bare/libm_shims.c')
int_old='        if (rsi && gok(rsi, 8)) *(uint64_t *)(void *)(guest + rsi) = p == start ? rdi : p;'
int_new='''        if (rsi && gok(rsi, 8)) {
            uint64_t end = p == start ? rdi : p;
            uint64_t token = lift_guest_write_begin(rsi, 8);
            *(uint64_t *)(void *)(guest + rsi) = end;
            lift_guest_write_end(token);
        }'''
math_old='        if (rsi && rsi + 8 <= gsize) *(uint64_t *)(void *)(guest + rsi) = end;'
math_new='''        /* Parse into host state first. No lease for a null or invalid endptr;
         * use subtraction so an address near UINT64_MAX cannot wrap the check. */
        if (rsi && rsi < gsize && 8 <= gsize - rsi) {
            uint64_t token = lift_guest_write_begin(rsi, 8);
            *(uint64_t *)(void *)(guest + rsi) = end;
            lift_guest_write_end(token);
        }'''
assert old_s.replace(int_old,int_new)==s,'integer parser or unrelated libc code changed'
assert old_m.replace('#include "hle_call.h"','#include "hle_call.h"\n#include "../switch/source/lift_guest_write.h"').replace(math_old,math_new)==m,'floating parser or unrelated libm code changed'
names=['strtol','strtoll','strtoull','_Stoul','_Stoull','_WStoul','strtod','wcstod','strtof'];imports=Path(sys.argv[2]) if len(sys.argv)>2 else Path('/home/icasula/e1-t40-game/artifacts/out/codex-imports/final/import_map.c');lines=imports.read_text().splitlines()
dispatch=(r/'runtime/switch/source/lift_dispatch.c').read_text();fast=dispatch[dispatch.index('static void lift_fast_init'):];fast_names=re.findall(r'!strcmp\(m->resolved_name,"([^"]+)"\)',fast)
reentrant=s[s.index('static int service_reentrant'):s.index('static LiftMutex *service_lock')];records=[]
for n in [*names,'atof']:
 found=[(i+1,l) for i,l in enumerate(lines) if '"'+n+'"' in l];assert len(found)==(0 if n=='strtof' else 1),(n,found)
 assert n not in fast_names and '"'+n+'"' in reentrant,n
 records.append(dict(name=n,imported=bool(found),guest_entry=hex(int(re.search(r'UINT64_C\((0x[0-9a-f]+)\)',found[0][1])[1],16)) if found else None,import_line=found[0][0] if found else None,import_record=found[0][1].strip() if found else None,provider='runtime/bare/libc_shims.c' if n in names[:6] else 'runtime/bare/libm_shims.c',write_bytes=0 if n=='atof' else 8,null_endptr_writes=False,fast_provider=None))
(o/'route-coverage.json').write_text(json.dumps(records,indent=2)+'\n')
(o/'source-audit.json').write_text(json.dumps(dict(base='1eba72921143ef72f28ddc58c76e1b77288f14ed',supported_endptr_entries=9,imported_endptr_entries=8,nonimported_supported=['strtof'],no_output_control=['atof'],parser_algorithms_unchanged=True,only_output_stores_modified=True,service_lock=False,reservation_bytes=8,raw_pointer_guard_fixed='libm: rsi < gsize && 8 <= gsize-rsi; no addition wraparound',import_map_path=str(imports),import_map_sha256=sha(imports.read_bytes()),libc_sha256=sha((r/'runtime/bare/libc_shims.c').read_bytes()),libm_sha256=sha((r/'runtime/bare/libm_shims.c').read_bytes()),host_writers_complete=False),indent=2)+'\n')
print('AUDIT PASS: 8 imported endptr entries + strtof; atof does not write; parsers unchanged')
