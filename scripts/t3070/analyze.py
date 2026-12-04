"""Offline guest-function ranking from immutable T3057 self-PC recordings."""
from pathlib import Path
import csv,json,re,hashlib,collections
R=Path('V:/masseffect/me1-sw2');O=R/'out/t3070';S=R/'out/t3057';O.mkdir(exist_ok=True)
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
profile=json.loads((S/'profile.json').read_text());identity=profile['identity']
assert profile['status']=='PASS_THREE_STABLE_WINDOWS'
for name,digest in profile['evidence'].items():assert sha(R/name)==digest,name
symbols=R/'out/t2772/native-symbols.txt';assert sha(symbols)==identity['native_symbols_sha256']
exe=Path(identity['binary']['path'].replace('/mnt/v/','V:/'));assert sha(exe)==identity['binary']['sha256']
linkmap=R/'out/t2737/off/thor.map';assert sha(linkmap)==identity['map_sha256']
ns={l.split()[-1]:int(l.split()[0],16) for l in symbols.read_text().splitlines() if len(l.split())>=3}
counts=collections.defaultdict(lambda:[0,0,0]);folded=0
for i in range(1,4):
 for row in csv.reader((S/f'window-{i}.csv').read_text().splitlines()):
  try:n=int(row[1]);tid=int(row[2])
  except (IndexError,ValueError):continue
  assert tid==profile['tid'];symbol=row[4].strip();dso=row[3].strip()
  local=re.fullmatch(r'L_fn_(0x[0-9a-f]+)_loc_0x[0-9a-f]+',symbol)
  if local:
   parent='_fn_'+local[1];assert ns[parent]<=ns[symbol];symbol=parent;folded+=1
  counts[dso,symbol][i-1]+=n
assert sum(sum(v) for v in counts.values())==profile['total_samples']
total=profile['total_samples'];rows=[]
for (dso,symbol),windows in counts.items():
 category='other_native';reason='Native symbol without narrower audited attribution';guest=None
 if not symbol or '[unknown]' in symbol or symbol.startswith('0x'):category='unknown';reason='Unresolved symbol'
 elif re.fullmatch(r'_fn_0x[0-9a-f]+',symbol):
  assert dso.endswith('/thor.elf') and symbol in ns
  category='guest';reason='Translated guest entry label in exact native ELF';guest=hex(int(symbol[6:],16))
 elif 'lookup' in symbol or 'dispatch_gen' in symbol:category='lookup';reason='Lookup/dispatch symbol name'
 elif symbol.startswith(('_recomp_call_shim','_recomp_indirect_call','_recomp_indirect_jump','_recomp_guest_context_v2','call_guest','guest_call','sw_trampoline','lift_dispatch','me1_dispatch','lift_guest_context')) or 'bridge' in symbol:
  category='bridge';reason='Entry, return, context or bridge symbol name'
 elif symbol.startswith(('host_shim_hit','me1_','shim_','sw_lib','lift_fast_','sce','_sce','hle_','lift_hle_')):
  category='HLE';reason='HLE/service symbol name'
 rows.append(dict(symbol=symbol,guest_address=guest,native_address=hex(ns[symbol]) if symbol in ns and dso.endswith('/thor.elf') else None,dso=dso,category=category,reason=reason,samples=sum(windows),window_samples=windows,percent_total_thread=100*sum(windows)/total))
rows.sort(key=lambda x:(-x['samples'],x['symbol'],x['dso']));guest=[r for r in rows if r['category']=='guest']
categories={c:dict(functions=sum(r['category']==c for r in rows),samples=sum(r['samples'] for r in rows if r['category']==c),percent_total_thread=100*sum(r['samples'] for r in rows if r['category']==c)/total) for c in ['guest','bridge','lookup','HLE','other_native','unknown']}
assert len(guest)>=50 and sum(c['samples'] for c in categories.values())==total
result=dict(task='T3070',status='PASS_EXISTING_CAPTURE_GUEST_TOP50',base=identity,source='out/t3057/profile.json',source_sha256=sha(S/'profile.json'),tid=profile['tid'],total_samples=total,window_samples=profile['window_samples'],identifiable_sampled_guest_functions=len(guest),categories=categories,folded_label_rows=folded,guest_top50=guest[:50],top50_samples=sum(r['samples'] for r in guest[:50]),top50_percent_total_thread=100*sum(r['samples'] for r in guest[:50])/total,all_functions=rows,symbol_map=str(symbols),link_map=str(linkmap),evidence=profile['evidence'],limits=['Self PCs only; percentages use all 9089 main-thread samples, not guest-only samples','Guest addresses decoded from translated _fn_0x labels, native mapping verified separately; addresses are not invented function names','Categories are explicit symbol-name attribution, not exclusive causal subsystem costs; library internals remain other_native','No callchains: bridge cost cannot be assigned to individual guest callers or individual save/restore instructions','No new capture, no optimized implementation, no Switch CPU/GPU performance claim'])
(O/'profile.json').write_text(json.dumps(result,indent=2))
for filename,selection in [('guest-top50.csv',guest[:50]),('functions-all.csv',rows)]:
 with (O/filename).open('w',newline='') as f:
  w=csv.writer(f);w.writerow(['rank','category','guest_address','symbol','samples','percent_total_thread','window1','window2','window3','native_address','dso'])
  w.writerows((i,r['category'],r['guest_address'],r['symbol'],r['samples'],r['percent_total_thread'],*r['window_samples'],r['native_address'],r['dso']) for i,r in enumerate(selection,1))
proposal=dict(task='T3070',status='PROPOSAL_ONLY',first_F2_change='Prototype a specialized nonblocking mathematical-HLE crossing for already resolved fixed import identities, reusing T2592 operation/result contracts, to avoid the generic context/dispatch crossing where its full contract is unnecessary.',evidence=dict(bridge=categories['bridge'],math_resolve=next(r for r in rows if r['symbol']=='me1_math_resolve.part.0'),top_bridge=[r for r in rows if r['category']=='bridge'][:3]),not_proven='Self sampling does not establish repeated resolver calls, context-copy instruction cost or per-import traffic. First verify the exact linked bridge and operation route before selecting one import; abandon if the specialization already exists or is not reached.',validation=['Reuse scripts/t2592/cache-main.c: exact integer/FP result, guest-memory effects, unchanged argument frame; cold/hot, collision, changed shim and nested reentry cases.','Add a focused ABI differential bank for the specialized crossing: live GPR/SIMD/flags, guest RSP pop exactly once, callbacks/reentrancy, exceptions and conservative generic route for unsupported imports.','After correctness, eight alternating parent/child pairs on the identical F4-V1+T2592 Thor bank, same restore/scene, diagnostics OFF and no sampler; measure principal CPU per SubmitFlip and paired variation.','Require a paired gain greater than internal variation with correction preserved; only then schedule physical validation.'],prior_tests={n:dict(status=(d:=json.loads((R/'out'/n/'evaluation.json').read_text()))['status'],principal={k:v for k,v in d['metrics']['principal'].items() if k not in ['modes','paired_percent']},accepted=d['optimization_accepted']) for n in ['t2737','t2747']},prior_direction='Decision #843: emitter C pilot -0.085% within variation; #853 full C++ slower by median +168.91%. This proposes a bounded bridge crossing, with no reopening of whole-corpus C/C++ or parity/semaphore expansion.',ceiling='All bridge self samples are an upper bound on removable bridge CPU, not a speedup forecast; helper call costs may lie elsewhere.')
(O/'f2-proposal.json').write_text(json.dumps(proposal,indent=2))
print(json.dumps(dict(total=total,identifiable_guest=len(guest),categories=categories,top50_percent=result['top50_percent_total_thread'],top_guest=guest[0]),indent=2))
