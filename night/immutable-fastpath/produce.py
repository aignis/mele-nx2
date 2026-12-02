"""Deterministic visibility-only C edit and production ASM reader-rejection probe."""
import hashlib,json,sys
from pathlib import Path
H=Path(__file__).resolve().parent
R=Path('/mnt/v/masseffect/me1-sw2');O=R/'out/night-20261201/immutable-fastpath'
def produce():
 recipe=json.loads((R/'out/night-20261201/indirect-immutable-fastpath-recipe.json').read_text())
 for p,h in recipe['input_hashes'].items():assert hashlib.sha256((R/p).read_bytes()).hexdigest()==h,p
 c=(R/'out/night-20261201/indirect-hash/dispatch_gen.c').read_text()
 old='static const uint32_t recomp_dispatch_index[262144]'
 assert c.count(old)==1
 c=c.replace(old,'__attribute__((visibility("hidden"))) const uint32_t recomp_dispatch_index[262144]')
 (O/'dispatch_gen.c').write_text(c)
 s=(R/'out/night-20261201/indirect-counter/bare_dispatch_guest.S').read_text()
 start=s.index('    .macro CACHE_FAST slow');end=s.index('    .macro CACHE_STORE',start)
 fast=s[start:end];original=fast
 for ins in ('tbnz x2,#0,','cbnz x3,','cbz x16,'):
  fast=fast.replace(ins+'.Lcache_miss\\@',ins+'.Limmutable_probe\\@')
 assert fast.count('.Limmutable_probe\\@')==4
 fast=fast.replace('    /* lift_quota_left', '.Limmutable_quota\\@:\n    /* lift_quota_left')
 fast=fast.replace('.Lcache_miss\\@:', '.Limmutable_probe\\@:\n    IMMUTABLE_PROBE .Limmutable_quota\\@, .Lcache_miss\\@\n.Lcache_miss\\@:')
 macro=(H/'probe.inc').read_text('utf-8-sig')
 s=s[:start]+macro+'\n'+fast+s[end:]
 s='#ifdef LIFT_INDIRECT_STATS\n#error T1792 pilot excludes indirect stats\n#endif\n'+s
 (O/'bare_dispatch_guest.S').write_text(s)
 # Reverse transformation proves all other ASM bytes, gates, quota and ordering retained.
 undo=fast.replace('.Limmutable_probe\\@','TEMP')
 undo=undo.replace('TEMP:\n    IMMUTABLE_PROBE .Limmutable_quota\\@, .Lcache_miss\\@\n','')
 undo=undo.replace('TEMP','.Lcache_miss\\@').replace('.Limmutable_quota\\@:\n','')
 assert undo==original
 (O/'transform-analysis.json').write_text(json.dumps(dict(only_reader_rejections=4,quota_unchanged=True,mutable_sync_unchanged=True,index_visibility_only=True,shared_macro_sha256=hashlib.sha256(macro.encode()).hexdigest()),indent=2))
if __name__=='__main__':produce()
