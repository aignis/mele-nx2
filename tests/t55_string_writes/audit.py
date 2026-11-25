from pathlib import Path
import json,re,hashlib,sys
r=Path(__file__).resolve().parents[2];o=Path(sys.argv[1]);o.mkdir(parents=True,exist_ok=True)
source=r/'runtime/bare/libc_shims.c';s=source.read_text();dispatch=(r/'runtime/switch/source/lift_dispatch.c').read_text()
names=['strcpy','strncpy','strcat','strlcpy','wcscpy','wcsncpy','wcscat','strtok_r','wcstok']
imports=Path(sys.argv[2]) if len(sys.argv)>2 else Path('/home/icasula/e1-t40-game/artifacts/out/codex-imports/final/import_map.c')
lines=imports.read_text().splitlines();records=[]
formula={
 'strcpy':'[dst, dst+min(strlen(src)+1,GUEST_SIZE-dst)); partial at window end as baseline',
 'strncpy':'[dst,dst+count); includes zero padding, no terminator when truncated',
 'strcat':'[dst+strlen(dst),dst+strlen(dst)+strlen(src)+1)',
 'strlcpy':'[dst,dst+min(strlen(src),capacity-1)+1) if capacity and whole capacity valid',
 'wcscpy':'[dst,dst+2*(min(source units,dmax-1,smax)+1)); UTF-16 terminator included',
 'wcsncpy':'[dst,dst+2*count); source-end/terminator zero padding preserved',
 'wcscat':'append suffix only; min(source units including terminator,dmax-existing,smax)*2 bytes',
 'strtok_r':'delimiter: 1 byte when present; then cursor: 8 bytes, including exhausted/empty',
 'wcstok':'delimiter: 2 bytes when present; then cursor: 8 bytes, including exhausted/empty'}
fast_section=dispatch[dispatch.index('static void lift_fast_init'):dispatch.index('static void lift_fast_init')+7000]
fast_names=re.findall(r'!strcmp\(m->resolved_name,"([^"]+)"\)',fast_section)
for n in names:
 found=[(i+1,l) for i,l in enumerate(lines) if '"'+n+'"' in l];assert len(found)==1,(n,found)
 number,line=found[0];site=int(re.search(r'UINT64_C\((0x[0-9a-f]+)\)',line)[1],16)
 assert n not in fast_names,n
 # All nine are classified reentrant, so their leases are outside service locks.
 reentrant=s[s.index('static int service_reentrant'):s.index('static LiftMutex *service_lock')];assert '"'+n+'"' in reentrant
 records.append(dict(name=n,guest_entry=hex(site),import_line=number,import_record=line.strip(),write_ranges=formula[n],effective_provider='hle_dispatch_body in runtime/bare/libc_shims.c',fast_table_provider=None,routes=['direct hle_dispatch/frame','host_shim_hit -> hle_dispatch_frame','generated AArch64 trampoline -> empty fast-table slot -> host_shim_hit']))
assert 'if (cpy) lim = units - 1;' in s
assert 'while (i < bytes && s[i])' in s
assert 'for (; i < bytes; i++)' in s
assert s.count('string_save_cursor(save, s + i')==4
assert 'uint64_t token = lift_guest_write_begin(save, 8);' in s
(o/'route-coverage.json').write_text(json.dumps(records,indent=2)+'\n')
(o/'source-audit.json').write_text(json.dumps(dict(base='afb1e455fbb764ba9bc8a2647091de1b9346f6f9',effective_entry_count=9,fast_registration_names=fast_names,source_sha256=hashlib.sha256(source.read_bytes()).hexdigest(),import_map_path=str(imports),import_map_sha256=hashlib.sha256(imports.read_bytes()).hexdigest(),string_service_locks=False,nested_reservations=False,growth_bounds_checked=True,host_writers_complete=False),indent=2)+'\n')
print('9 effective entries; no alternate fast writer; range/growth/service classification PASS')
