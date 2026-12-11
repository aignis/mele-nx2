"""python scripts/t3095/test.py ELF OUT; synthetic bank rendered with final ELF formats."""
from pathlib import Path
import sys,re,json,subprocess,hashlib,importlib.util
W=Path(__file__).resolve().parents[2];elf=Path(sys.argv[1]).resolve();out=Path(sys.argv[2]).resolve();out.mkdir(parents=True,exist_ok=True)
s=importlib.util.spec_from_file_location('reader',W/'scripts/t3088/analyze.py');a=importlib.util.module_from_spec(s);s.loader.exec_module(a)
subprocess.run([sys.executable,str(W/'scripts/t3088/test.py'),str(out/'bank')],check=True)
strings=[x.decode() for x in re.findall(rb'[ -~]{16,}',elf.read_bytes())]
def fmt(prefix):
 found=[x for x in strings if x.startswith(prefix)];assert len(found)==1,(prefix,found);return found[0]
sampler=fmt('build=%s run=%s tick=%llu SAMPLER');bridge=fmt(' present_bridge_valid=');profile=fmt('PROFILE valid=');cpu=fmt('cpu_main_ms=');clock=fmt('clk_cpu_mhz=')
def render(f,args):return re.sub(r'%(\d*\.?\d*)(?:ll|l|z)([udiux])',r'%\1\2',f)%tuple(args)
# Preserve every actual PROFILE field and conversion, with controlled synthetic values.
specs=json.loads((out/'bank/specs.json').read_text())
for label,spec in specs.items():
 p=Path(spec['run_dir'])/'t8-telemetry.log';lines=['OVERLAY MARK tramo=1 ts=0']
 for seq in range(22):
  values=[]
  for key,conv in re.findall(r'(\w+)=(%[-.\d]*(?:ll|l|z)?[sudiux])',profile):values.append(seq*100 if key=='frames' else 1 if key=='valid' else '' if conv.endswith('s') else 0)
  payload=render(profile,values);clocks=render(clock,[998,1007,3200,0]);cpus=render(cpu,[1000,500,0]);b=render(bridge,[1,seq*100,seq*100])
  lines.append(render(sampler,[label,'bank',seq*5000,seq,0,0,0,0,payload,' ',cpus,clocks,'','','','',b]))
 p.write_text('\n'.join(lines)+'\n')
specfile=out/'specs.json';specfile.write_text(json.dumps(specs,indent=2))
result=out/'result.json';command=[sys.executable,str(W/'scripts/t3088/analyze.py'),'windows',str(specfile),str(result)];subprocess.run(command,check=True);r=json.loads(result.read_text());assert r['eligible']
windows=r['sessions']['control']['windows'];attribution={}
for frame,expected in [(650,[]),(701,[1]),(1101,[2]),(1501,[3]),(1901,[])]:
 actual=[w['index'] for w in windows if any(lo<=frame<=hi for lo,hi in w['frame_ranges'])];assert actual==expected,(frame,actual);attribution[frame]=actual
assert [(w['start_tick'],w['end_tick']) for w in windows]==[(35000,55000),(55000,75000),(75000,95000)]
# A crossing around profile_source is ambiguous: no per-window attribution allowed.
p=Path(specs['control']['run_dir'])/'t8-telemetry.log';original=p.read_text();p.write_text(original.replace('present_after=800','present_after=801'))
bad=out/'ambiguous.json';pbad=subprocess.run(command[:-1]+[str(bad)]);b=json.loads(bad.read_text());assert pbad.returncode==2 and not b['eligible'] and 'sessions' not in b
p.write_text(original)
receipt=dict(status='PASS',scope='Synthetic calls and timing; final linked ELF format strings; no console reproduction',elf_sha256=hashlib.sha256(elf.read_bytes()).hexdigest(),formats=dict(sampler=sampler,bridge=bridge,profile=profile,cpu=cpu,clock=clock),reader_changed=False,windows_ms=[[35000,55000],[55000,75000],[75000,95000]],frame_attribution=attribution,ambiguous=b,command=command,future_windows='python scripts/t3088/analyze.py windows SPECS.json RESULT.json',future_trace='python scripts/t3088/analyze.py trace RUN/present-waits.jsonl TRACE.json',specs_schema={'control':{'run_dir':'CONTROL_RUN'},'f1':{'run_dir':'F1_RUN'}},requirements='Each run: present-waits.jsonl and t8-telemetry.log with one persisted OVERLAY MARK. Fixed #834 windows; clocks 998/1007/3200, diagnostic OFF. Full closure and recorded equal idle boundaries required. Ambiguity conservatively rejects window analysis; trace mode remains invocation-only.')
(out/'receipt.json').write_text(json.dumps(receipt,indent=2)+'\n');print('PASS final ELF formats; frames 701/1101/1501 in windows 1/2/3; frame650/1901 excluded; crossing rejected without attribution')

