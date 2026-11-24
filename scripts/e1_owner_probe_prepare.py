#!/usr/bin/env python3
"""Prepare an isolated host-only owner observation build from the executed baseline."""
from pathlib import Path
import argparse,shutil,subprocess,json
p=argparse.ArgumentParser();p.add_argument('--baseline',type=Path,required=True);p.add_argument('--output',type=Path,required=True);a=p.parse_args()
r=Path(__file__).resolve().parents[1];out=a.output.resolve();out.mkdir(parents=True,exist_ok=False)
shutil.copytree(a.baseline/'src',out/'src',copy_function=shutil.copy2)
shutil.copytree(a.baseline/'build-full',out/'build',copy_function=shutil.copy2)
for name in ['runtime/switch/source/lift_sync.c','runtime/switch/source/lift_wait_graph.h','runtime/host/owner_probe.h']:
 shutil.copy2(r/name,out/'src'/name)
main=out/'src/runtime/host/main.c';s=main.read_text();anchor='extern int me1_current_slot(void);';assert s.count(anchor)==1
s=s.replace(anchor,anchor+'\n#include "lift_sync.h"\n#include "owner_probe.h"')
anchor='(void)sig; (void)info; ucontext_t *uc = (ucontext_t *)context; if (!uc) return;';assert s.count(anchor)==1;s=s.replace(anchor,anchor+'\n    owner_capture(uc);')
anchor='    host_flag_observe();';assert s.count(anchor)==1;s=s.replace(anchor,anchor+'\n    owner_observe(); owner_capture(uc);')
anchor='    if (n < 0) return 3;';assert s.count(anchor)==1;s=s.replace(anchor,anchor+'\n    owner_init();');main.write_text(s)
# These objects embed the changed diagnostic record ABI; Make does not track its header.
for name in ['main.o','lift_sync.o','lift_threads.o','sw_libc_shims.o','lift_dispatch.o','lift-host']:
 (out/'build'/name).unlink()
cmd=json.loads((a.baseline/'build-full-command.json').read_text());cmd=[('BUILD='+str(out/'build')) if x.startswith('BUILD=') else ('EXTRA_CFLAGS=-DLIFT_YIELD_QUOTA=4096 -DLIFT_WAIT_GRAPH -DLIFT_OWNER_PROBE') if x.startswith('EXTRA_CFLAGS=') else x for x in cmd]
(out/'build-command.json').write_text(json.dumps(cmd,indent=2)+'\n')
with (out/'build.log').open('w') as f:q=subprocess.run(cmd,cwd=out/'src/runtime/host',stdout=f,stderr=subprocess.STDOUT)
(out/'build-exit.json').write_text(json.dumps({'exit':q.returncode})+'\n');raise SystemExit(q.returncode)
