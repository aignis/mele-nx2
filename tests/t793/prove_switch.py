#!/usr/bin/env python3
"""Root actual guest dispatch and SAMPLER with70 providers, without generating NRO."""
from pathlib import Path
import hashlib,json,subprocess
r=Path(__file__).resolve().parents[2];o=r/'out/t793/switch';base=Path('/home/icasula/e2-t735-nro70-audio-observable/runtime/switch/build-70-audio-observable-ME1')
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
providers=[base/'lift_render_job.o',base/'lift_dispatch.o']
inputs=[o/'common/build-runtime-lift-gfx/lift_session.o',o/'common/build-runtime-lift-gfx/lift_threads.o',o/'candidate/build-runtime-lift-gfx/bare_dispatch_guest.o',o/'candidate/build-runtime-lift-gfx/dispatch_gen.o',*providers]
initial={str(p):sha(p) for p in providers}
cmd=['/opt/devkitpro/devkitA64/bin/aarch64-none-elf-ld','-r','--gc-sections','--undefined=lift_profile_sample','--undefined=_recomp_indirect_call','--undefined=_recomp_indirect_jump',*map(str,inputs),'-o',str(o/'sampler-contract.o')]
p=subprocess.run(cmd,capture_output=True,text=True);(o/'sampler-contract.log').write_text(p.stdout+p.stderr);assert p.returncode==0,p.stderr
nm=subprocess.check_output(['/opt/devkitpro/devkitA64/bin/aarch64-none-elf-nm',str(o/'sampler-contract.o')],text=True)
required=['recomp_indirect_hits','recomp_indirect_slow','recomp_lookup_calls','lift_hle_calls','lift_render_flips','lift_threads_cpu_window','lift_threads_sample_cpu','recomp_lookup_guest_row']
found={}
for symbol in required:
 lines=[l for l in nm.splitlines() if l.split() and l.split()[-1]==symbol]
 assert len(lines)==1 and lines[0].split()[-2] not in ['U','w','v'],(symbol,lines)
 found[symbol]=lines[0]
for p in providers:assert sha(p)==initial[str(p)]
proof={'command':cmd,'definitions':found,'baseline_providers':initial,'purpose':'Actual70 providers retained through live guest/SAMPLER roots; no absent-counter/frame diagnostic in correct integration. Relocatable proof only, not final NRO/physical execution.'}
(o/'sampler-contract.json').write_text(json.dumps(proof,indent=2)+'\n')
bank=r/'out/t793/counters-exact/result.json';assert bank.is_file()
for file,digest in json.loads(bank.read_text())['source_sha256'].items():assert sha(r/file)==digest,file

abi=r/'out/t793/abi-results.json';abi_results=json.loads(abi.read_text());assert {x['suite'] for x in abi_results}=={'slow-none','slow-legacy','slow-row','hle-reentry'};assert all(x['rc']==0 for x in abi_results)
delivery={'base':'3e9e0ba6','branch':'e3/t805-indirect75','task':'T805 variant75','objects':str(o/'objects.json'),'runtime_inputs':str(o/'table-preservation.json'),'sampler_link_proof':str(o/'sampler-contract.json'),'bank':str(bank),'slow_and_hle':str(abi),'session':'CPU5_SESSION_PASS; base70 audio sources unchanged','integration':'Both variants link common lift_session.o/lift_threads.o and exactly one bare_dispatch_guest.o/dispatch_gen.o pair. Control uses legacy cache+same counters; candidate uses INDIRECT_CACHE_FLAGS=-DLIFT_INDIRECT_ROW_CACHE for both dispatch TUs. Header depfiles generated. No corpus object changes. E2 must clean-link/check_nro its final NRO.','behavior':'Atomic pointers to immutable16-byte rows,32KiB cache vs128KiB legacy. C ABI, fallback, quota, diagnostics and hit/slow accounting retained. Mixed pairs fail link.','measurement':'Existing SAMPLER5s line: cpu5_span_ms, guest_flip frames, hit/slow/C-lookup/HLE deltas, main/guest CPU ns and per-frame us with explicit validity/guest completeness. C lookup includes direct entries: never label it indirect slow. Guest CPU sum excludes duplicate main handle; lifecycle/generation/read failures mark guest coverage partial without hiding main CPU.','limits':['No Switch physical performance or correctness validation. Extra row indirection may offset fewer barriers: compare instrumented control vs candidate in same scene.','QEMU stress is empirical, not hardware-order proof. Immutable static rows and release/acquire establish lifetime/order contract.','Only sealed static dispatch table: dynamic code unloading would need new invalidation/lifetime handling.','No flags/TSO/clocks/audio changes; no NRO or FTP.']}
delivery['test_dependencies']=['464e9db8','299440d0']
sources=['runtime/bare/dispatch_guest.S','runtime/switch/Makefile.runtime-lift','runtime/switch/source/lift_session.c','runtime/switch/source/lift_threads.c','runtime/switch/source/lift_cpu_window.h','tools/gen_dispatch_table.py','scripts/patch_dispatch_counter.py']
delivery['source_sha256']={p:sha(r/p) for p in sources}
runtime=(r/'runtime/switch/source/lift_threads.c').read_text();fixture=(r/'out/t793/hle-reentry/fixture.c').read_text();matched={}
for name in ['lift_hle_enter','lift_hle_leave','lift_quota_tick','lift_spin_yield_c']:
 begin=runtime.index('void '+name+'(');depth=0
 for end in range(runtime.index('{',begin),len(runtime)):
  if runtime[end]=='{':depth+=1
  elif runtime[end]=='}':
   depth-=1
   if not depth:break
 body=runtime[begin:end+1];assert body in fixture,name;matched[name]=hashlib.sha256(body.encode()).hexdigest()
delivery['HLE_current_functions_match_executed_fixture']=matched
delivery['variant']=75
delivery['origin_commit']='18c73fca578c01d4125ad9f5c13045ac240c5b6d'
delivery['commit']=subprocess.check_output(['git','-C',str(r),'rev-parse','HEAD'],text=True).strip()
delivery['diagnostic']='Preserved: base70 lift_diag_block is NOT empty, even disabled it calls lift_quota_tick. No diagnostic removal is justified.'
delivery['ABI']='299440d0 banks rerun: fast hit preserves FPCR/FPSR, NZCV, live registers and SIMD; only32-byte scratch save before hit branch, no608-byte SAVE or helper call. Slow legal clobber and hostile FP environment observation match baseline (no stronger FPCR/FPSR restore claim).'
delivery['uniformity']='All six delivered Switch objects compiled on ext4 using devkitA64 and one source tree, with depfiles. No shared video_core ABI headers changed. Unmodified70 provider objects used only in relocatable link proof, not supplied as replacements.'
delivery['limits'][0]='No Switch physical performance or correctness validation; E2 must clean-link/check_nro75 and compare instrumented control vs candidate in same scene.'
(r/'out/t793/delivery.json').write_text(json.dumps(delivery,indent=2)+'\n')
print('SWITCH_LINK_CONTRACT_PASS definitions='+str(len(found)))
print('DELIVERY',r/'out/t793/delivery.json')
