"""SYNTHETIC point -> adapter JSON -> converter; verify semantic SHA key."""
import hashlib
import importlib.util
import json
from pathlib import Path
import subprocess

R=Path(__file__).resolve().parents[2]
O=Path('/mnt/v/masseffect/me1-sw2/out/t2734')
T=Path('/tmp/me1-build/t2734/point-adapter')
T.mkdir(parents=True,exist_ok=True)
mock=(R/'tests/t2729/switch.h').read_text()
start=mock.index('typedef struct { unsigned dummy; } Sha256Context;')
end=mock.index('uint64_t armGetSystemTick',start)
mock=mock[:start]+'''extern unsigned char *SHA256(const unsigned char *,size_t,unsigned char *);
#include <assert.h>
typedef struct { unsigned char bytes[1024];size_t n; } Sha256Context;
static inline void sha256ContextCreate(Sha256Context *c){c->n=0;}
static inline void sha256ContextUpdate(Sha256Context *c,const void *p,size_t n){assert(n<=sizeof(c->bytes)-c->n);memcpy(c->bytes+c->n,p,n);c->n+=n;}
static inline void sha256ContextGetHash(Sha256Context *c,void *out){SHA256(c->bytes,c->n,out);}
''' +mock[end:]
# Source verification streams 16KiB; use one-shot host SHA for that fixture via
# a sufficiently sized bounded context (synthetic only).
mock=mock.replace('bytes[1024]','bytes[32768]')
(T/'switch.h').write_text(mock)
sha=hashlib.sha256(bytes(0x4000)).hexdigest()
header='''#include "lift_calibration.h"
static const LiftCalLayout cal_layout={.image_size=0x4000,.arena_size=1048576,.world_slot=0x100,.engine_slot=0x108,.names=0x200,.image_sha={'''+','.join('0x'+sha[i:i+2] for i in range(0,64,2))+'''}};
static const struct { uint64_t pc;unsigned n;unsigned char bytes[24]; } cal_anchors[]={{1,1,{0}}};
'''
(T/'cal_layout.h').write_text(header)
cmd=['cc','-std=gnu11','-g','-Wall','-Wextra','-Werror','-Wno-misleading-indentation',
     '-fsanitize=address,undefined','-Dclock_gettime=cal_test_clock_gettime',
     '-I'+str(T),'-I'+str(R/'runtime/switch/source'),str(R/'tests/t2734/adapter.c'),
     str(R/'runtime/switch/source/lift_calibration.c'),'-l:libcrypto.so.3','-o',str(T/'adapter')]
p=subprocess.run(cmd,text=True,capture_output=True)
(O/'point-adapter-build.log').write_text(p.stdout+p.stderr)
assert p.returncode==0,p.stderr
spec=importlib.util.spec_from_file_location('converter',R/'scripts/t2726/convert.py')
c=importlib.util.module_from_spec(spec);spec.loader.exec_module(c)
identity=dict(capture_build='a'*32,base_sha256=c.BASE,guest_sha256=c.GUEST,fixture_kind='SYNTHETIC_POINT_NOT_PHYSICAL')
results={}
for case in ('valid','missing_map','bad_transform'):
    d=O/'synthetic-point'/case;d.mkdir(parents=True,exist_ok=True)
    flag=d/'sdmc:/me1/calibration.enable';flag.parent.mkdir(parents=True,exist_ok=True)
    flag.write_bytes(b'T2717 CALIBRATION ONLY\n')
    (flag.parent/'guest_image.bin').write_bytes(bytes(0x4000))
    capture=d/'calibration.jsonl'
    if capture.exists():capture.unlink()  # own synthetic O_EXCL output only
    p=subprocess.run([str(T/'adapter'),case],cwd=d,text=True,capture_output=True)
    (d/'test.log').write_text(p.stdout+p.stderr);assert p.returncode==0,p.stderr
    cfg,rec=c.convert(capture.read_bytes(),identity)
    w=rec['witness'];assert w['scene_ready'] is None and not w['source_transform_validated']
    if case=='valid':
        assert w['point_found']==63
        parts=['T2734_POINT_V1',w['package'],w['logical_map'],w['world_type'],w['controller_type'],w['pawn_type']]
        payload=b''.join(x.encode()+b'\0' for x in parts)+bytes.fromhex(w['transform_hex'])
        assert hashlib.sha256(payload).hexdigest()==w['point_signature_sha256']
    else:assert not w['point_signature_sha256'] and w['point_found']!=63
    (d/'receipt.json').write_text(json.dumps(rec,indent=2)+'\n')
    results[case]='PASS_SYNTHETIC_NEVER_READY'
(O/'point-adapter-results.json').write_text(json.dumps(dict(task='T2734',results=results,command=cmd,limits='Synthetic memory/VM/clock; real host SHA256; not physical calibration'),indent=2)+'\n')
print(json.dumps(results,indent=2))
