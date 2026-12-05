"""One compiler-visibility variant; reuse the exact accepted generator and providers."""
from pathlib import Path
import hashlib,importlib.util,json,subprocess,os,time
R=Path('/mnt/v/masseffect/me1-sw2');O=R/'out/t3538';S=O/'source';S.mkdir(parents=True,exist_ok=True)
W=Path(__file__).resolve().parents[2]
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def load(p):return json.loads(p.read_text())
prior=R/'out/t2981-v7';r=load(prior/'receipt.json')
for name,h in r['compiled'].items():
 p=prior/'source'/name;assert sha(p)==h,name
 (S/name).write_bytes(p.read_bytes())
emitter=R/'out/t2915/sources/emit.py';spec=importlib.util.spec_from_file_location('preserved_emit',emitter);m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
generated,stats=m.emit((S/'tree.cpp').read_text());assert generated==(S/'candidate.cpp').read_text()
old='extern "C" uint64_t candidate_budget(GuestContext*ctx,uint64_t quota){'
assert generated.count(old)==1
candidate=generated.replace(old,'extern "C" __attribute__((always_inline)) inline uint64_t candidate_budget(GuestContext*ctx,uint64_t quota){')
(S/'candidate_inline.inc').write_text(candidate)
(S/'bank_unity.cpp').write_text('#include "candidate_inline.inc"\n#include "bank.cpp"\n')
# Native F4 and reference instruction semantics are unchanged. Only the C++
# bank sees the generated definition, allowing inlining and context optimization.
command=r['commands'][1].copy();command=[v.replace(str(prior),str(O)) for v in command]
command.remove(str(S/'candidate.cpp'));command[command.index(str(S/'bank.cpp'))]=str(S/'bank_unity.cpp')
command[command.index('-o')+1]=str(O/'inline.elf')
# Assemble the inherited native corpus, never edit its instructions.
cc=command[:command.index('-include')]
p=subprocess.run(cc+['-c',str(S/'native.S'),'-o',str(O/'native.o')],capture_output=True,text=True);(O/'native-build.log').write_text(p.stdout+p.stderr);assert p.returncode==0,p.stderr
p=subprocess.run(command,capture_output=True,text=True);(O/'build.log').write_text(p.stdout+p.stderr);assert p.returncode==0,p.stderr
receipt=dict(task='T3538',status='BUILT_EQUIVALENCE_PENDING_NO_TIMING_BANK',change='Only unity visibility and always_inline candidate_budget; original generated bodies, helpers, providers and native F4 corpus unchanged',emitter=dict(path=str(emitter),sha256=sha(emitter),stats=stats,regenerated_matches_accepted=True),prior_receipt=dict(path=str(prior/'receipt.json'),sha256=sha(prior/'receipt.json')),command=command,compiled={p.name:sha(p) for p in S.iterdir() if p.is_file()},binary=dict(path=str(O/'inline.elf'),sha256=sha(O/'inline.elf')),prior_cpp_slowdown_median_percent=168.9085593980202,required_cpp_reduction_to_match_F4_percent=100*(1-1/2.689085593980202),hypothesis='Inlining could remove calls and context loads/stores across budget boundaries; magnitude unknown, zero or regression possible',gain_estimate=dict(accredited_ms_publication=0,local_exploratory_reduction_percent=[0,20],basis='Planning hypothesis only; does not yet cover the required >62.8% reduction; no Switch frequency or call-count attribution'),comparison='If equivalence passes, direct AB/BA F4 native tree versus inline C++ using T2980 protocol, identical tree, state and callback providers. Old C++ retained as separate historical reference; do not infer whole-game gain.',limits=['PoC tree only, no whole-game C++ integration or NRO modified','No timed benchmark run by this script','1152 full contexts and guest-memory cases in existing bank are the semantic gate; QEMU times are not performance evidence'])
(O/'build.json').write_text(json.dumps(receipt,indent=2));print('BUILT',receipt['binary'],flush=True)
