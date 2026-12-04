"""Reuse T3095's final-format fixtures; no QEMU or physical runs.
python scripts/t3099/test.py ROOT_OUT (root containing t2643, t3090, t3095).
"""
from pathlib import Path
import sys,subprocess,json,re,hashlib
R=Path(sys.argv[1]).resolve();O=R/'t3099';O.mkdir(exist_ok=True);W=Path(__file__).resolve().parents[2];sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
elf=R/'t2643/switch-nx2.elf';data=elf.read_bytes();assert b'present-waits.jsonl' not in data and b'present_bridge_valid=' not in data
assert b't8-telemetry.log' in data and b'SAMPLER seq=' in data
control_format=next(x.decode() for x in re.findall(rb'[ -~]{16,}',data) if b'SAMPLER seq=' in x)
assert control_format=='build=%s run=%s tick=%llu SAMPLER seq=%llu errno=%d snapshot_busy=%d snapshot_error=%d final=%d %s%s%s %s%s%s%s%s'
specs={}
for label in ('control','f1'):
 src=R/'t3095/bank/example'/label;dst=O/label;dst.mkdir(exist_ok=True);text=(src/'t8-telemetry.log').read_text()
 if label=='control':text=re.sub(r' present_bridge_valid=\d+ present_before=\d+ present_after=\d+','',text)
 (dst/'t8-telemetry.log').write_text(text)
 if label=='f1':(dst/'present-waits.jsonl').write_bytes((src/'present-waits.jsonl').read_bytes())
 specs[label]=dict(run_dir=str(dst))
assert not (O/'control/present-waits.jsonl').exists()
specfile=O/'specs.json';specfile.write_text(json.dumps(specs,indent=2));cmd=[sys.executable,str(W/'scripts/t3099/analyze.py'),str(specfile),str(O/'result.json')];subprocess.run(cmd,check=True);r=json.loads((O/'result.json').read_text());assert r['eligible'] and not r['control_waits']['available']
assert all(w['frames']==400 for t in r['telemetry'].values() for w in t['windows']);assert all(w['elapsed_ms_frame']==50 for t in r['telemetry'].values() for w in t['windows'])
assert all(w['ms_frame']['present_ns']==8 for w in r['f1_waits']['windows'])
cases=[]
for label,old,new,name in [('control','clk_cpu_mhz=998','clk_cpu_mhz=999','control-clock'),('control','seq=8 ','seq=10 ','control-gap'),('f1','present_after=800','present_after=801','f1-crossing'),('f1','clk_gpu_mhz=1007','clk_gpu_mhz=900','f1-clock')]:
 p=O/label/'t8-telemetry.log';original=p.read_text();assert old in original;p.write_text(original.replace(old,new));result=O/(name+'.json');proc=subprocess.run(cmd[:-1]+[str(result)]);bad=json.loads(result.read_text());assert proc.returncode==2 and not bad['eligible'];cases.append(dict(case=name,reasons=bad['reasons']));p.write_text(original)
p=O/'f1/present-waits.jsonl';original=p.read_text();p.write_text('\n'.join(original.splitlines()[:-1])+'\n');badfile=O/'f1-open-trace.json';proc=subprocess.run(cmd[:-1]+[str(badfile)]);assert proc.returncode==2;cases.append(dict(case='f1-open-trace',reasons=json.loads(badfile.read_text())['reasons']));p.write_text(original)
receipt=dict(status='PASS',scope='Local synthetic bank reused from T3095, not console execution',control=dict(elf_sha256=sha(elf),nro_sha256=sha(R/'t2643/F4-V1-T2592-ME1.nro'),sampler_format=control_format,telemetry_producer=True,present_trace_producer=False),candidate_elf_sha256=sha(R/'t3090/switch-nx2.elf'),command=cmd,future_command='python scripts/t3099/analyze.py SPECS.json RESULT.json',specs_schema={'control':{'run_dir':'CONTROL_RUN'},'f1':{'run_dir':'T3090_RUN'}},negative_cases=cases,positive='Three #834 windows: 400 frames, 50 ms elapsed/frame each; f1-only present 8 ms/invocation; control trace absent',reader_changes='New asymmetric wrapper; T2677/T3087/T3088 unchanged')
(O/'receipt.json').write_text(json.dumps(receipt,indent=2)+'\n');print('PASS control telemetry only + final T3090 formats; 3 windows; 5 gate rejection cases')
