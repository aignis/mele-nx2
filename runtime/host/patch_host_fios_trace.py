#!/usr/bin/env python3
"""Apply host-only FIOS enumeration diagnostics to the generated libc shim."""
from pathlib import Path
import sys
p = Path(sys.argv[1])
s = p.read_text(encoding="utf-8-sig")
repls = [
('    int used;\n    char key[512];', '    int used;\n    unsigned host_seq;\n    char key[512];'),
('            h->cur = filelist_start;\n            h->lastdir[0] = 0;', '            h->cur = filelist_start;\n            h->host_seq = 0;\n            h->lastdir[0] = 0;'),
('        int name_off = m + h->klen;', '        int name_off = m + h->klen;'),
('        fp[m] = 0;\n        *(uint64_t *)(void *)(e + 0)', '''        fp[m] = 0;
        if (fios_suffix(h->key, "CookedOrbis/")) {
            printf("HOST_FIOS_DH_ENTRY dh=%d seq=%u name=%.*s name_hex=", d, h->host_seq++, n, rest);
            for (int j = 0; j < n; j++) printf("%02x", (unsigned char)rest[j]);
            printf(" path=%s size=%llu statFlags=%u nameLength=%d fullPathLength=%d offsetToName=%d\\n",
                   fp, (unsigned long long)(is_dir ? 0 : fl_size(l)), is_dir ? 1u : 2u, n, m, name_off);
            fflush(0);
        }
        *(uint64_t *)(void *)(e + 0)'''),
('    h->cur = 0;\n    return FIOS_E_EOF;', '    if (fios_suffix(h->key, "CookedOrbis/")) { printf("HOST_FIOS_DH_END dh=%d total=%u\\n", d, h->host_seq); fflush(0); }\n    h->cur = 0;\n    return FIOS_E_EOF;'),
('            fios_log(name, p, res == 0 || res == FIOS_E_BAD_SIZE);\n            if (sync) return res;', '            if (fios_suffix(p, "CookedOrbis")) { printf("HOST_FIOS_DH_OPEN call=%s path=%s buffer_len=%llu result=0x%llx actual_count=%llu\\n", sync ? "sync" : "async", p, (unsigned long long)blen, (unsigned long long)res, (unsigned long long)count); fflush(0); }\n            fios_log(name, p, res == 0 || res == FIOS_E_BAD_SIZE);\n            if (sync) return res;'),
]
for old, new in repls:
    if old not in s:
        raise SystemExit(f"anchor missing: {old[:60]!r}")
    s = s.replace(old, new, 1)
p.write_text(s)
