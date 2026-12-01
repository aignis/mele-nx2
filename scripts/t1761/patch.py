"""Sealed 133 lookup: condition only its diagnostic RMW on sample enable."""
import hashlib,sys
from pathlib import Path
p=Path(sys.argv[1]); s=p.read_bytes()
assert hashlib.sha256(s).hexdigest()=='5bc51de691368406243d3541627469e19cd7a5e1473c3826ddf9dbbec669ea59'
old=b'''    unsigned long calls = __atomic_add_fetch(&recomp_lookup_calls, 1, __ATOMIC_RELAXED);
    if (__atomic_load_n(&recomp_sample_enabled, __ATOMIC_RELAXED) && (calls & 0xFFFFul) == 0)
        recomp_note_target(rip, calls);'''
new=b'''    if (__atomic_load_n(&recomp_sample_enabled, __ATOMIC_RELAXED)) {
        unsigned long calls = __atomic_add_fetch(&recomp_lookup_calls, 1, __ATOMIC_RELAXED);
        if ((calls & 0xFFFFul) == 0)
            recomp_note_target(rip, calls);
    }'''
assert s.count(old)==1
Path(sys.argv[2]).write_bytes(s.replace(old,new))
