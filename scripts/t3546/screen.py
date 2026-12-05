"""Short counterbalanced Thor screen of immutable F4 and inline C++ tree ELFs."""
from pathlib import Path
import hashlib,json,subprocess,time,datetime,statistics,shlex
R=Path('V:/masseffect/me1-sw2');O=R/'out/t3546';O.mkdir(exist_ok=True)
load=lambda p:json.loads(p.read_text());sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
plan=load(R/'out/t3538/comparison-plan.json');eq=load(R/'out/t3538/equivalence.json');assert eq['status']=='PASS_1152_DIRECT_F4_CPP_CONTEXT_MEMORY_CASES'
assert sha(R/'out/t3538/equivalence.json')==plan['equivalence']['sha256']
legacy=load(R/'out/t2980/tree-manifest.json');adb=legacy['adb'];serial=legacy['serial']
# Reuse the retained timing protocol's exact clock observation command.
src=subprocess.check_output(['git','--git-dir='+str(R/'.git'),'show','e2/t2980-f4-prefix:scripts/t2980/tree_pairs.py'],text=True,encoding='utf-8-sig');ns={'__name__':'retained_t2980'};exec(compile(src,'retained-T2980-tree-pairs','exec'),ns);CLOCKS=ns['CLOCKS']
def call(args,timeout=240):
 p=subprocess.run([adb,'-s',serial,*args],capture_output=True,text=True,timeout=timeout)
 with (O/'adb.jsonl').open('a') as f:f.write(json.dumps(dict(utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),args=args,rc=p.returncode,stdout=p.stdout,stderr=p.stderr))+'\n')
 assert p.returncode==0,(args,p.stderr,p.stdout);return p.stdout
shell=lambda s:call(['shell',s])
assert not (O/'started.json').exists(),'No automatic retry of attempted windows'
assert not shell('ps -A | grep -E "thor.elf|lift-host|pad-input|pad-absent|simpleperf|t2901-|t3546-" || true').strip(),'Thor occupied'
binaries={'f4':Path(plan['control']['path']),'inline':Path(plan['candidate']['path'].replace('/mnt/v/','V:/'))}
for mode,p in binaries.items():assert sha(p)==plan['control' if mode=='f4' else 'candidate']['sha256']
remote='/data/local/tmp/me1-t3546-'+str(time.time_ns());shell('mkdir '+shlex.quote(remote))
for mode,p in binaries.items():
 target=remote+'/t3546-'+mode;call(['push',str(p),target]);shell('chmod 755 '+target);assert shell('sha256sum '+target).split()[0]==sha(p)
(O/'started.json').write_text(json.dumps(dict(remote=remote,order=['f4','inline','inline','f4'],repetitions=32,stabilization_seconds=30,scope='Short screen, same full 1152 cases and providers; no whole-game measurement'),indent=2))
rows=[]
for leg,mode in enumerate(['f4','inline','inline','f4']):
 print('STABILIZE',leg,mode,flush=True);time.sleep(30)
 before=shell(CLOCKS);start=time.monotonic()
 text=shell('ME1_GFX_DIAG=0 ME1_BRIDGE_DIAG=0 ME1_TIMING_REPEATS=32 taskset 1 '+remote+'/t3546-'+mode)
 elapsed=time.monotonic()-start;after=shell(CLOCKS)
 (O/f'{leg}-{mode}.stdout').write_text(text);(O/f'{leg}-{mode}.clocks').write_text(before+'\nAFTER\n'+after)
 timings=[json.loads(line) for line in text.splitlines() if line.startswith('{')];assert len(timings)==1
 t=timings[0];assert t['traversals']==1152*32 and not t['diagnostics'];assert 'PASS cases=1152 callbacks=576' in text
 assert t['checksum']==191115072*32
 rows.append(dict(leg=leg,mode=mode,timing=t,elapsed_s=elapsed,binary_sha256=sha(binaries[mode]),stdout_sha256=sha(O/f'{leg}-{mode}.stdout'),clocks_sha256=sha(O/f'{leg}-{mode}.clocks')))
 (O/'windows.json').write_text(json.dumps(rows,indent=2));print('MEASURED',leg,mode,t['ns_per_traversal'],flush=True)
v={m:[r['timing']['ns_per_traversal'] for r in rows if r['mode']==m] for m in ['f4','inline']}
paired=[100*(rows[1]['timing']['ns_per_traversal']/rows[0]['timing']['ns_per_traversal']-1),100*(rows[2]['timing']['ns_per_traversal']/rows[3]['timing']['ns_per_traversal']-1)]
loses=min(v['inline'])>max(v['f4']) and min(paired)>5
r=dict(task='T3546',decision='PARK_CLEAR_REGRESSION_NO_EXTENSION' if loses else 'SCREEN_INCONCLUSIVE_OR_BETTER_REQUIRES_FULL_GATE',windows=rows,ns_per_tree_traversal=v,paired_candidate_minus_control_percent=paired,paired_mean_percent=statistics.mean(paired),previous_cpp_tree_median_regression_percent=168.9085593980202,equivalence=plan['equivalence'],reference_plan_sha256=sha(R/'out/t3538/comparison-plan.json'),limits=['Two counterbalanced screen pairs only, no eight-pair CI claimed.','32 repeats rather than 256; same full 1152 cases, functions, providers, memory/context assertions and effects.','CPU pinned to mask 1; DVFS observed at endpoints, not fixed; observation does not normalize elapsed times.','Wall-clock function traversal cost including two clocks and native F4 context bridge; not CPU principal ms/publication.','No physical function frequency or positive whole-game ms/publication estimate; NROs unchanged.','No functions expanded; >=30 percent reduction gate remains unmet until direct F4 measurement proves it.'])
(O/'evaluation.json').write_text(json.dumps(r,indent=2));print(json.dumps(dict(decision=r['decision'],paired_percent=paired,ns=v)),flush=True)
