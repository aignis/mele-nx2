from pathlib import Path
import subprocess,shutil,json,hashlib
R=Path(__file__).resolve().parents[2];W=Path('/mnt/v/masseffect/me1-sw2/out/t1087')
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
assert not subprocess.check_output(['git','status','--porcelain'],cwd=R,text=True)
commit=subprocess.check_output(['git','rev-parse','HEAD'],cwd=R,text=True).strip();O=W/commit[:8];O.mkdir(exist_ok=False)
subprocess.run(['git','bundle','create',str(O/'candidate.bundle'),'8588962f..HEAD'],cwd=R,check=True)
items=[(n,R/'out/replay'/n) for n in ['core.cpp','adapter.s']]+[('model.h',R/'tests/t1087/model.h')]
items += [(n,R/'out/trial'/n) for n in ['code_125.s','build.json','lift-host-t1087-cpp']]
items += [(n,R/'out/trial/switch'/n) for n in ['code_125.o','libt1087_cpp.a','core.o','adapter.o']]
items += [(n,W/n) for n in ['boundary.json','cfg.json','qemu-tests.log','host-tests.log']]
items += [('summary.json',W/'trial/summary.json'),('core-cost.json',W/'cost01/repeats.json'),('trace-thor.log',W/'trace03/thor.log'),('trace-receipt.json',W/'trace03/receipt.json')]
for name,src in items:shutil.copyfile(src,O/name)
evidence={str(p.relative_to(W)):sha(p) for folder in ['capture02','trace03','cost01'] for p in (W/folder).rglob('*') if p.is_file()}
receipt=dict(commit=commit,branch='e1/t1087-cpp-core',base='8588962f',tooling_parent='eb9976b4',selection='EXPERIMENT_RETAINED_NOT_PROMOTED',artifacts={p.name:sha(p) for p in O.iterdir() if p.is_file()},evidence=evidence,validation='32 real states and 4096 deterministic mutations; 186/186 instructions covered. Ordered write address/width/value traces, guest GPRs, SIMD, context and flags compared on independent arenas. Unique CFG exit fixes RIP=0x6053af. Coverage build omits timing loops.',limits='No certified whole-frame improvement or full-game equivalence. Diagnostic bank retains script pin deviations in summary.json. No promotion to NRO on current evidence; Switch archive remains experimental and unlinked.',integration='code_125.o replaces the exact b1 linked corpus object only; libt1087_cpp.a contains core and guest ABI adapter. E2 must verify target source identity before any separately authorized composition in integration/me1. No FTP.')
(O/'receipt.json').write_text(json.dumps(receipt,indent=2));print('PACKAGE_PASS',O,flush=True)
