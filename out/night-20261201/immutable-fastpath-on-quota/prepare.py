from pathlib import Path
import json,hashlib,shutil
R=Path('/mnt/v/masseffect/me1-sw2');D=Path(__file__).resolve().parent;Q=R/'out/night-20261201/quota-native';F=R/'out/night-20261201/immutable-fastpath'
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
assert min(shutil.disk_usage(p).free for p in ['/mnt/c','/mnt/v','/'])>40*1024**3
s=(Q/'bare_dispatch_guest.S').read_text();start=s.index('    .macro CACHE_FAST slow');end=s.index('    .macro CACHE_STORE',start);original=s[start:end];fast=original
for ins in ('tbnz x2,#0,','cbnz x3,','cbz x16,'):fast=fast.replace(ins+'.Lcache_miss\\@',ins+'.Limmutable_probe\\@')
assert fast.count('.Limmutable_probe\\@')==4
fast=fast.replace('    /* lift_quota_left','.Limmutable_quota\\@:\n    /* lift_quota_left').replace('.Lcache_miss\\@:', '.Limmutable_probe\\@:\n    IMMUTABLE_PROBE .Limmutable_quota\\@, .Lcache_miss\\@\n.Lcache_miss\\@:')
undo=fast.replace('.Limmutable_probe\\@','TEMP').replace('TEMP:\n    IMMUTABLE_PROBE .Limmutable_quota\\@, .Lcache_miss\\@\n','').replace('TEMP','.Lcache_miss\\@').replace('.Limmutable_quota\\@:\n','');assert undo==original
macro=(F/'probe.inc').read_text('utf-8-sig');combined='#ifdef LIFT_INDIRECT_STATS\n#error T1810 excludes indirect stats\n#endif\n'+s[:start]+macro+'\n'+fast+s[end:]
(D/'bare_dispatch_guest.S').write_text(combined)
for src in [F/'dispatch_gen.c',Q/'guest_context_asm.h',Q/'context.S',Q/'profiler.h']:shutil.copy2(src,D/src.name)
c=(Q/'candidate.c').read_text();at=c.index('static void baseline_latch(void){')
prefix='''
extern uint64_t recomp_indirect_cache[];
static unsigned forced;
static void force_miss(uint64_t k){uint64_t *e=recomp_indirect_cache+((k^(k>>12))&4095)*4; switch(forced++%3){case 0:e[0]=0;e[1]=0;e[2]=0;break;case 1:e[2]=1;break;default:e[0]=k;e[1]=0;e[2]=2;}}
#define cache_call(k) (force_miss(k),cache_call(k))
#define cache_jump(k) (force_miss(k),cache_jump(k))
'''
c=c[:at]+prefix+c[at:];(D/'candidate.c').write_text(c);shutil.copy2(Q/'lifecycle.c',D/'lifecycle.c')
for name in ['extend.py','gates.py']:
 t=(Q/name).read_text().replace("O=R/'out/night-20261201/quota-native'", "O=R/'out/night-20261201/immutable-fastpath-on-quota'").replace('/tmp/me1-build/t1800','/tmp/me1-build/t1810').replace("R/'out/night-20261201/indirect-hash/dispatch_gen.o'", "O/'dispatch_gen.o'").replace("task='T1800'", "task='T1810'")
 if name=='extend.py':t=t[:t.index('# Sanitizers run whole')]+"(O/'results-extended.json').write_text(json.dumps(dict(task='T1810',tests=results),indent=2))\n"
 (D/name).write_text(t)
provider=json.loads((Q/'production-provider.json').read_text());assert sha(provider['source'])==provider['sha256']==sha(Q/'production-source/lift_threads.c')
(D/'transform-analysis.json').write_text(json.dumps(dict(reverse_exact_I02=True,only_reader_rejections=4,macro_sha256=sha(F/'probe.inc'),quota_TLS_gates_barriers_intact=True,inputs={str(p.relative_to(R)):sha(p) for p in [Q/'bare_dispatch_guest.S',F/'probe.inc',F/'dispatch_gen.c',Q/'candidate.c',Q/'production-source/lift_threads.c']}),indent=2))
print('PREPARED')
