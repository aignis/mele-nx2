from pathlib import Path
import subprocess,json,hashlib,time
W=Path(__file__).resolve().parents[2];R=Path('/mnt/v/masseffect/me1-sw2');O=R/'out/t3116';O.mkdir(exist_ok=True);B=Path('/tmp/me1-build/t3116');B.mkdir(parents=True,exist_ok=True)
s=(W/'renderer/base133/layers/09/liverpool.cpp').read_text();macros=s[s.index('#define YIELD(name)'):s.index('std::array<u8, 48_KB>')]
fixture=(W/'scripts/t3116/fixture.cpp').read_text().replace('MACROS','#define FIBER_EXIT\n#define FIBER_ENTER(x)\n'+macros)
(B/'fixture.cpp').write_text(fixture)
prefix=Path('/home/icasula/e3-t235-arm-toolchain/root/usr/aarch64-linux-gnu');inc=prefix/'include/c++/13'
cmd=['clang++-19','--target=aarch64-linux-gnu','-std=c++23','-O1','-pthread','-DR0V3_TEST','-nostdinc++','-isystem',str(inc),'-isystem',str(inc/'aarch64-linux-gnu'),'-isystem',str(inc/'backward'),'-I'+str(W/'renderer/base133/layers/01'),'-I'+str(W/'runtime/switch/source/t2736'),'-c',str(B/'fixture.cpp'),'-o',str(B/'fixture.o')]
p=subprocess.run(cmd,capture_output=True,text=True);(O/'compile.log').write_text(p.stdout+p.stderr);assert p.returncode==0,p.stderr
# Actual profile implementation supplies the existing T3018 calls; sampler is included above.
cmd2=cmd.copy();cmd2[cmd2.index('-c')+1]=str(W/'runtime/switch/source/t2736/profile.cpp');cmd2[-1]=str(B/'profile.o');subprocess.run(cmd2,check=True)
link=['aarch64-linux-gnu-gcc','-pthread',str(B/'fixture.o'),str(B/'profile.o'),'/home/icasula/e3-t235-arm-toolchain/root/usr/lib/gcc-cross/aarch64-linux-gnu/13/libstdc++.a','-lm','-o',str(B/'fixture.elf')];subprocess.run(link,check=True)
rows=[];run=str(time.time_ns())
for mode in ['off','suspend','nested','nested_yield','unknown','failure_start','failure_end','cut_cp','cut_foreign','crossframe']:
 dest=O/(mode+'-'+run+'-'+hashlib.sha256((B/'fixture.elf').read_bytes()).hexdigest()[:12]);out=Path(str(dest)+'.segments.json');assert not out.exists(),'Use a new fixture build or preserve previous outputs before repeating'
 p=subprocess.run(['qemu-aarch64-static','-cpu','cortex-a53','-L','/usr/aarch64-linux-gnu',str(B/'fixture.elf'),str(dest),mode],capture_output=True,text=True,timeout=60);(O/(mode+'.log')).write_text(p.stdout+p.stderr);assert p.returncode==0,p.stderr
 if mode=='off':assert not out.exists();rows.append(dict(mode=mode,status='PASS'));continue
 d=json.loads(out.read_text());rs=d['segments'];assert len({r['sequence'] for r in rs})==len(rs)
 closed=[r for r in rs if r['closed']];assert all(a['end']['wall_ns']<=b['begin']['wall_ns'] for a,b in zip(closed,closed[1:]))
 for t in d['tickets']:
  rr=[r for r in rs if r['kind']==0 and r['ticket']==t['ticket']];assert t['known_cpu_ns']==sum(r['cpu_ns'] or 0 for r in rr);assert t['resumed_wall_ns']==sum(r['wall_ns'] for r in rr);assert t['segments']==len(rr)
  if t['complete']:assert all(r['closed'] and r['cpu_valid'] and not r['partial'] for r in rr)
 if mode in ('failure_start','failure_end','cut_foreign'):assert not d['global']['complete'] and any(not t['complete'] for t in d['tickets'])
 else:
  assert d['global']['complete'];g=d['global'];assert g['delta_cpu_ns']==g['resumed_cpu_ns']+g['gap_cpu_ns']+g['instrumentation_cpu_ns'];assert g['wall_ns']==g['interval_wall_ns']
 if mode=='crossframe':assert any(r['first_frame']!=r['last_frame'] for r in rs if r['kind']==0)
 if mode=='unknown':assert d['tickets'][0]['ticket']==0 and not d['tickets'][0]['complete']
 if mode=='cut_foreign':assert any(r['partial'] and not r['closed'] for r in rs)
 if mode in ('suspend','nested','nested_yield'):
  assert {t['ticket'] for t in d['tickets']}=={101,202};assert all(t['latency_ns']>t['resumed_wall_ns'] for t in d['tickets']);assert len({r['task'] for r in rs if r['kind']==0})==4
 rows.append(dict(mode=mode,status='PASS',intervals=len(rs),evidence=str(out),sha256=hashlib.sha256(out.read_bytes()).hexdigest()));print('PASS',mode,flush=True)
(O/'test.json').write_text(json.dumps(dict(status='PASS_QEMU',rows=rows,compile=cmd,profile_compile=cmd2,link=link,binary_sha256=hashlib.sha256((B/'fixture.elf').read_bytes()).hexdigest(),limits='Injected deterministic reader under AArch64 QEMU; not Horizon SVC permissions, GPU or physical timing'),indent=2))
