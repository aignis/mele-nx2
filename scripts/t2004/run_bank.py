"""Reuse T8b's actual C bridge/C++ submit fixture with asynchronous expectations."""
import pathlib, subprocess, sys, json
R=pathlib.Path(sys.argv[1]);O=pathlib.Path(sys.argv[2]);O.mkdir(parents=True,exist_ok=True)
W=pathlib.Path('/tmp/me1-build/t2004/bank');W.mkdir(parents=True,exist_ok=True)
for name in ['blackbox116.h','candidate115.h','t1285_snapshot.h','t8_diag_switches.h']:(W/name).write_text('#pragma once\n')
# Keep the production submit section verbatim. Exclude unrelated telemetry facade.
s=(R/'renderer/base133/layers/01/backend.cpp').read_text();end=s.index('#endif // !T8B_SUBMIT_TEST')+len('#endif // !T8B_SUBMIT_TEST');(W/'backend.cpp').write_text(s[:end]+'\n')
flags=['-O1','-g','-pthread','-fsanitize=address,undefined','-fno-omit-frame-pointer','-I'+str(R/'scripts/t2004'),'-I'+str(R/'renderer/base133/layers/01'),'-I'+str(R/'runtime/switch/source')]
commands=[['clang-19',*flags,'-Dmalloc=bridge_test_malloc','-Dfree=bridge_test_free','-Dmemcpy=bridge_test_memcpy','-c',str(R/'runtime/switch/source/lift_videocore_bridge.c'),'-o',str(W/'bridge.o')],['clang++-19',*flags,'-std=c++23','-DT8B_SUBMIT_TEST',str(W/'backend.cpp'),str(R/'scripts/t2004/test_backend.cpp'),str(W/'bridge.o'),'-o',str(W/'test_backend')],[str(W/'test_backend')]]
rows=[]
for i,cmd in enumerate(commands):
 p=subprocess.run(cmd,capture_output=True,text=True,timeout=120);(O/f'bank-{i}.log').write_text(p.stdout+p.stderr);rows.append(dict(command=cmd,returncode=p.returncode));print(i,p.returncode,p.stdout,p.stderr[-2000:] if p.returncode else '',flush=True)
 if p.returncode:raise SystemExit(p.returncode)
(O/'bank.json').write_text(json.dumps(dict(status='PASS',commands=rows,real_bridge=True,real_backend_submit=True,real_bounded_queue=True,sanitizers='ASan/UBSan',gpu='fake CP, deterministic stopped-work stepping; no Vulkan/physical claim'),indent=2))
