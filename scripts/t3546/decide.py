"""Decide from completed short-screen legs; never relaunch or modify measurements."""
from pathlib import Path
import hashlib,json,re,statistics
R=Path('V:/masseffect/me1-sw2');O=R/'out/t3546';sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
rows=json.loads((O/'windows.json').read_text());assert len(rows) in (2,4)
for r in rows:
 assert sha(O/f"{r['leg']}-{r['mode']}.stdout")==r['stdout_sha256'];assert sha(O/f"{r['leg']}-{r['mode']}.clocks")==r['clocks_sha256']
 text=(O/f"{r['leg']}-{r['mode']}.stdout").read_text();assert 'PASS cases=1152 callbacks=576' in text
 assert r['timing']['checksum']==6115682304 and r['timing']['traversals']==36864
 clock=(O/f"{r['leg']}-{r['mode']}.clocks").read_text();r['policy0_endpoint_khz']=[int(v) for v in re.findall(r'CPU:/sys/devices/system/cpu/cpufreq/policy0\s+(\d+)',clock)];assert len(r['policy0_endpoint_khz'])==2
f4=[r['timing']['ns_per_traversal'] for r in rows if r['mode']=='f4'];cpp=[r['timing']['ns_per_traversal'] for r in rows if r['mode']=='inline']
pct=100*(statistics.mean(cpp)/statistics.mean(f4)-1);assert min(cpp)>max(f4)*1.05,'Not a clear loss: retain supervisor/full gate'
r=dict(task='T3546',decision='PARK_CLEAR_DIRECT_F4_REGRESSION_NO_EXTENSION',completed_legs=len(rows),ns_tree_traversal=dict(f4=f4,inline=cpp),candidate_minus_control_percent=pct,delta_ns_per_tree=statistics.mean(cpp)-statistics.mean(f4),windows=rows,previous_result_preserved=dict(path=str(R/'out/t2980/receipt.json'),sha256=sha(R/'out/t2980/receipt.json'),median_regression_percent=168.9085593980202),equivalence=dict(path=str(R/'out/t3538/equivalence.json'),sha256=sha(R/'out/t3538/equivalence.json')),limits=['Early stopping for a large observed regression; no eight-pair or statistical acceptance claim.','Same full 1152 cases/functions/providers/effects, 32 repeats; checksums/context/memory assertions pass.','30s stabilization and CPU mask 1; frequency sampled only before/after, not held fixed.','ns per tree traversal measured with CLOCK_MONOTONIC_RAW, includes two reads and F4 native context bridge.','No whole-thread CPU ms/publication or physical Switch speed inference.','No expansion: >=30 percent reduction versus F4 not met; no NRO composition or modification.'])
(O/'decision.json').write_text(json.dumps(r,indent=2));print(json.dumps(dict(decision=r['decision'],ns=r['ns_tree_traversal'],regression_percent=pct,delta_ns=r['delta_ns_per_tree'])))
