from pathlib import Path
import subprocess,json,hashlib
W=Path(__file__).resolve().parents[2];O=Path('/mnt/v/masseffect/me1-sw2/out/t3312');B=Path('/tmp/me1-build/t3312-bank');O.mkdir(parents=True,exist_ok=True);B.mkdir(parents=True,exist_ok=True)
s=(W/'renderer/base133/base/t8_diag_switches.cpp').read_text();fragment=s[s.index('void t8_diag_reset(void)'):s.index('int t8_diag_get_breakdown(')]
# Compile the production settings functions verbatim, omitting unrelated renderer telemetry.
(B/'diag.cpp').write_text('#include "t8_diag_switches.h"\n#include "lift_renderer_settings.h"\n#include <mutex>\nnamespace {std::mutex settings_mutex;uint64_t settings_revision=1;}\nnamespace T662 {enum{Immediate};std::atomic<unsigned> mode;}\nnamespace T63 {std::atomic<unsigned> changes;}\nextern "C" {\n'+fragment+'\n}\n')
cmd=['g++','-std=c++23','-O1','-g','-pthread','-fsanitize=address,undefined','-I'+str(W/'renderer/base133/layers/01'),str(B/'diag.cpp'),str(W/'scripts/t3312/bank.cpp'),'-o',str(B/'bank')]
p=subprocess.run(cmd,capture_output=True,text=True);(O/'bank-build.log').write_text(p.stdout+p.stderr);assert p.returncode==0,p.stderr
p=subprocess.run([str(B/'bank')],capture_output=True,text=True);(O/'bank.log').write_text(p.stdout+p.stderr);assert p.returncode==0,p.stderr
(O/'bank.json').write_text(json.dumps(dict(status='PASS',scope='Actual settings functions + shared production observation adapter; fake runtime/pass provider, native concurrent diag setters; no GPU/physical claim',command=cmd,fragment_sha256=hashlib.sha256(fragment.encode()).hexdigest(),result=p.stdout),indent=2));print(p.stdout)
