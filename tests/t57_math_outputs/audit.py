from pathlib import Path
import json,re,hashlib,subprocess,sys
r=Path(__file__).resolve().parents[2];o=Path(sys.argv[1]);o.mkdir(parents=True,exist_ok=True)
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
source=r/'runtime/bare/libm_shims.c';s=source.read_text();old=subprocess.check_output(['git','-C',str(r),'show','6ada75f4:runtime/bare/libm_shims.c']).decode()
a=s.index('/* Publish scalar outputs');b=s.index('/* Returns 1 when `name`');assert s[:a]==old[:old.index('/* Returns 1 when `name`')]
helper=s[a:b];normalized=s[:a]+s[b:]
for name,next_name in [('frexp','modf'),('modf','sincos'),('sincos','__isnanf')]:
 def bounds(text,n):return text.index('    if (EQ("'+n+'")')
 a=bounds(normalized,name);b=bounds(normalized,next_name);x=bounds(old,name);y=bounds(old,next_name);normalized=normalized[:a]+old[x:y]+normalized[b:]
assert normalized==old,'unassigned code, endptr writers or numerical kernels changed'
assert 'bytes <= gsize - address' in helper and 'last - first < bytes' in helper
assert helper.index('__builtin_memcpy(guest + a, s, bytes);')<helper.index('__builtin_memcpy(guest + b, c, bytes);')
assert helper.index('m_publish(a, s, bytes, gsize);')<helper.index('m_publish(b, c, bytes, gsize);')
assert s.count('__builtin_memcpy(guest +')==3
assert s.count('*(uint64_t *)(void *)(guest + rsi) = end;')==1
names=['frexp','frexpf','modf','modff','sincos','sincosf'];imports=Path(sys.argv[2]) if len(sys.argv)>2 else Path('/home/icasula/e1-t40-game/artifacts/out/codex-imports/final/import_map.c');lines=imports.read_text().splitlines()
libc=(r/'runtime/bare/libc_shims.c').read_text();reentrant=libc[libc.index('static int service_reentrant'):libc.index('static LiftMutex *service_lock')]
dispatch=(r/'runtime/switch/source/lift_dispatch.c').read_text();fast=dispatch[dispatch.index('static void lift_fast_init'):];fast_names=re.findall(r'!strcmp\(m->resolved_name,"([^"]+)"\)',fast);records=[]
for n in names:
 found=[(i+1,l) for i,l in enumerate(lines) if '"'+n+'"' in l];assert len(found)==(0 if n=='modff' else 1),(n,found)
 assert n not in fast_names and '"'+n+'"' in reentrant,n
 width=4 if n in ['frexp','frexpf','modff','sincosf'] else 8;pair=n.startswith('sincos')
 records.append(dict(name=n,imported=bool(found),guest_entry=hex(int(re.search(r'UINT64_C\((0x[0-9a-f]+)\)',found[0][1])[1],16)) if found else None,import_line=found[0][0] if found else None,import_record=found[0][1].strip() if found else None,provider='runtime/bare/libm_shims.c',output_bytes=width,output_count=2 if pair else 1,reservations='exact union when overlapping; otherwise individual valid ranges in sine/cosine order' if pair else 'single exact range if valid',null_output_writes=False,fast_provider=None))
(o/'route-coverage.json').write_text(json.dumps(records,indent=2)+'\n')
(o/'source-audit.json').write_text(json.dumps(dict(base='6ada75f4d9f453fbab5fb8750f6c791155af79bd',supported_entries=6,imported_entries=5,nonimported_supported=['modff'],numerical_kernels_unchanged=True,endptr_writers_unchanged=True,unassigned_code_unchanged=True,sine_before_cosine=True,overlap_union_max_bytes=15,nested_reservations=False,service_lock=False,remaining_direct_guest_store='the already protected T56 endptr store',libm_guest_outputs_complete=True,source_sha256=sha(source),import_map_path=str(imports),import_map_sha256=sha(imports),host_writers_complete=False),indent=2)+'\n')
print('AUDIT PASS: six variants, five imports; kernels/endptr unchanged; ordered overlap union')
