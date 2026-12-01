from pathlib import Path
import subprocess,json,hashlib,sys,shutil
r=Path('/mnt/v/masseffect/me1-sw2');w=Path('/mnt/v/masseffect/wt-e1-native-compose');o=r/'out/cached-upload-on133';d=w/'scripts/t1694/sources';d.mkdir(parents=True,exist_ok=True);t=Path('/tmp/me1-build/t1694');t.mkdir(parents=True,exist_ok=True)
def blob(p):return subprocess.check_output(['git','-C',str(r),'show','397a90ed6231fc7f7e61787ab247d828ce6d0403:'+p])
for n in ['runtime_lift.c','lift_overlay.c','lift_overlay.h']:(d/n).write_bytes(blob('runtime/switch/source/'+n))
for n in ['cached_ui.c','telemetry-contract.h']:shutil.copyfile(o/'ui-source'/n,d/n)
# Apply only E2's exact overlay patch to the base bytes.
a=subprocess.run(['patch','--batch',str(d/'lift_overlay.c'),str(o/'overlay.patch')],capture_output=True,text=True);assert a.returncode==0,a.stdout+a.stderr
(d/'runtime_lift.c').write_text((o/'runtime_lift.c.base').read_text());s=(d/'runtime_lift.c').read_text();s=s.replace('#include "lift_overlay.h"','#include "lift_overlay.h"\n#include "telemetry-contract.h"')
s=s.replace('    padInitializeAny(&pad);','    padInitializeAny(&pad);\n    if (!me1_cached_ui_boot_selector(&pad)) {\n        mark("CACHED_BOOT selector cancelled or configure failed");\n        return 0;\n    }\n    /* Do not let confirmation or an applet exit leak into the guest. */\n    for (;;) {\n        if (!appletMainLoop()) return 0;\n        padUpdate(&pad);\n        if (!padGetButtons(&pad)) break;\n        svcSleepThread(16666667);\n    }')
s=s.replace('    lift_overlay_runtime_init();','    lift_overlay_runtime_init();\n    /* Replay configuration into overlay.log now that its per-run sink is open. */\n    {\n        Me1CachedTelemetry cached;\n        if (me1_cached_snapshot(&cached) && cached.abi == ME1_CACHED_ABI) {\n            lift_overlay_log("CACHED_CONFIG requested=%u effective=%u fallback=%u upload_type=%u upload_flags=0x%x download_type=%u download_flags=0x%x frozen=1 logger=ready",\n                cached.requested, cached.effective, cached.fallback,\n                cached.upload_type, cached.upload_flags, cached.download_type, cached.download_flags);\n        } else {\n            lift_overlay_log("CACHED_CONFIG effective=UNKNOWN snapshot=failed frozen=1 logger=ready");\n        }\n    }')
(d/'runtime_lift.c').write_text(s)
hist=json.loads((r/'out/124-terminal-runtime/evidence/compile-commands.json').read_text());cmd=next(c for c in hist if any(x.endswith('/runtime_lift.c') for x in c));cmd=cmd[:cmd.index('-c')];i=cmd.index('-MF');del cmd[i:i+2];cmd=[x for x in cmd if x!='-MD'];cmd.insert(1,'-I'+str(d))
sys.path.insert(0,str(w/'scripts'));from compile_with_receipt import parse_depfile
jobs=[]
for n in ['runtime_lift','cached_ui','lift_overlay']:
 src=d/(n+'.c');dep=t/(n+'.d');obj=t/(n+'.o');c=cmd+['-MD','-MF',str(dep),'-c',str(src),'-o',str(obj)]
 a=subprocess.run(c[:c.index('-c')]+['-M',str(src)],capture_output=True,text=True);assert a.returncode==0,a.stderr
 headers=[]
 for f in parse_depfile(str(dep)):
  f=Path(f).resolve()
  if f==src:continue
  data=f.read_bytes();gp='scripts/t1694/dependencies/'+hashlib.sha256(data).hexdigest()+'/'+f.name;dst=w/gp;dst.parent.mkdir(parents=True,exist_ok=True);dst.write_bytes(data);headers.append([gp,str(f)])
 jobs.append(dict(name=n,command=c,source=str(src),source_git='scripts/t1694/sources/'+n+'.c',object=str(obj),depfile=str(dep),headers=headers))
(o/'runtime-ui-jobs.json').write_text(json.dumps(jobs,indent=2));print([(j['name'],len(j['headers'])) for j in jobs])
