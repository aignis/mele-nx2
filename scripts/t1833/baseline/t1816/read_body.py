from pathlib import Path
s=Path('/home/icasula/e2-t1476-compose125/runtime/switch/source/sw_libc_shims125.c').read_text();i=s.index('if (str_eq(name, "memcmp"))');print(s[i:i+500]);i=s.index('static int gok(');print(s[i:i+500])
