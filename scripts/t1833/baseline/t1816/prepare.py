from pathlib import Path
import hashlib,json
O=Path('/mnt/v/masseffect/me1-sw2/out/night-20261201/fast-memcmp');H=Path(__file__).resolve().parent
s=Path('/home/icasula/e1-t1472-runtime-diagnostic/runtime/switch/source/lift_dispatch.c').read_bytes();assert hashlib.sha256(s).hexdigest()=='078534f35d4db92cc76f81410a07db446855383c63bb65b84edf6d0701d2fcff'
(H/'provider-lift_dispatch.c').write_bytes(s)
text=s.decode();a='    int tier2=tier2_env && tier2_env[0]==\'1\' && !tier2_env[1];';b=a+'\n    const char *memcmp_env=getenv("ME1_FAST_MEMCMP");\n    int memcmp_only=memcmp_env && memcmp_env[0]==\'1\' && !memcmp_env[1];';text=text.replace(a,b);text=text.replace('else if (tier2 && !strcmp(m->resolved_name,"memcmp"))','else if ((tier2 || memcmp_only) && !strcmp(m->resolved_name,"memcmp"))');(H/'candidate-lift_dispatch.c').write_text(text)
print('CANDIDATE_PREPARED')
