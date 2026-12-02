"""Verify E1 incremental objects and wrap resolution; prepare, never link an NRO."""
from pathlib import Path
import subprocess,json,hashlib,shutil
R=Path('/mnt/v/masseffect/me1-sw2');W=R/'out/wt-e2-fixed';O=R/'out/t2244-runtime-lifecycle';B=Path('/tmp/me1-build/t2244');O.mkdir(exist_ok=True);B.mkdir(parents=True,exist_ok=True)
read=lambda p:json.loads(Path(p).read_text());sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
def dump(n,x):(O/n).write_text(json.dumps(x,indent=2)+'\n')
for p in ['/mnt/c','/mnt/v','/tmp']:assert shutil.disk_usage(p).free>40*1024**3
life=read(W/'scripts/t2221/lifecycle-receipt.json');a=Path(life['archive']['path']);assert sha(a)==life['archive']['sha256']
check=R/'out/t2221-runtime-trace/switch-check.json';assert sha(check)==life['switch_receipt_sha256'];c=read(check);assert len(c['units'])==5
s=(W/'scripts/t2142/package.py').read_text();ns={'dig':lambda b:hashlib.sha256(b).hexdigest()};exec(s[s.index('def members('):s.index('a=read(W/')],ns);members=ns['members'];am=members(a);assert len(am)==6 and 'lift_runtime_trace_sink.o' in am
G=['git','--git-dir='+str(R/'.git')];rows=[]
for x in c['units']:
 name=Path(x['object']).name;assert am[name]==x['sha256'];b=subprocess.check_output(G+['show','2ad29dce:runtime/switch/source/'+Path(x['source']).name]);h=hashlib.sha256(b).hexdigest();crlf=hashlib.sha256(b.replace(b'\n',b'\r\n')).hexdigest();assert x.get('source_sha256',h) in [h,crlf]
 assert '-DLIFT_RUNTIME_TRACE=1' in x['command'];rows.append(dict(member=name,sha256=am[name],source_blob_sha256=h,compiled_source_sha256=x.get('source_sha256'),provenance_gap=None if 'source_sha256' in x else 'E1 targeted wrapper receipt lacks source hash; generated receipt required'))
# Actual libnx chosen by the F2 search path. A relocatable link proves providers,
# not final NRO selection/interception or full runtime closure provenance.
nx=next(p for p in [Path('/opt/devkitpro/libounce/lib/libnx.a'),Path('/opt/devkitpro/libnx/lib/libnx.a')] if p.exists())
cmd=['/opt/devkitpro/devkitA64/bin/aarch64-none-elf-ld','-r','--wrap=threadCreate','--wrap=threadClose','--whole-archive',str(a),'--no-whole-archive',str(nx),'-Map='+str(O/'wrap-resolution.map'),'-o',str(B/'wrap-resolution.o')]
p=subprocess.run(cmd,capture_output=True,text=True);(O/'wrap-resolution.log').write_text(p.stdout+p.stderr);assert p.returncode==0,p.stderr[-1500:]
nm=subprocess.check_output(['/opt/devkitpro/devkitA64/bin/aarch64-none-elf-nm',str(B/'wrap-resolution.o')],text=True);(O/'wrap-resolution.nm').write_text(nm);symbols={line.split()[-1]:line.split()[-2] for line in nm.splitlines() if len(line.split())>=2}
for name in ['threadCreate','threadClose','__wrap_threadCreate','__wrap_threadClose']:assert symbols.get(name) in ['T','t'],(name,symbols.get(name))
assert '__real_threadCreate' not in symbols and '__real_threadClose' not in symbols
renderer=read(W/'metadata/tasks/T2234/receipt.json');assert sha(R/renderer['archive']['path'])==renderer['archive']['sha256']
plan=read(R/'out/t2181-f2/link-command.json');plan['command'][1:1]=life['required_link_flags'];plan.update(task='T2244',status='PREPARE_ONLY_NOT_EXECUTABLE_FINAL_INPUTS_PENDING',pending=['Final E1 confirmation/controller/export','Compile full LiftMutex/LiftCond consumer closure uniformly and generate compile_with_receipt provenance','Replace accredited runtime inputs, add sink/wrapper/controller; do not link this template unchanged','Final map/nm must revalidate both wrappers, then QEMU/check_nro and T2229/ISA parallel'],renderer_archive=renderer['archive'],capture='OFF/ON/OFF explicit bounded ABI2; retain cfg0 and old profiler OFF; no full capture claim')
dump('link-template.json',plan)
r=dict(task='T2244',status='PASS_INCREMENTAL_COHERENCE_AND_RELOCATABLE_WRAP_RESOLUTION_ONLY',E1_commit='2ad29dce90a50146527085e41209c3dc1370f737',archive=life['archive'],members=am,compiled_C_sources=rows,sink='sixth archive member matches shared sink; final generated provenance still required',wrap_link_command=cmd,libnx=dict(path=str(nx),sha256=sha(nx)),resolved_symbols={k:symbols[k] for k in ['threadCreate','threadClose','__wrap_threadCreate','__wrap_threadClose']},renderer=renderer['archive'],final_NRO=False,limits=['E1 six-object archive is targeted compile evidence, not full runtime header closure or generated provenance.','Relocatable link is not final NRO interception proof; final map and selected input hashes remain mandatory.','No capture, QEMU/check_nro, ISA, FTP or optimization acceptance.','Corpus and other F2 inputs not mutated; final link must verify frozen hashes.','New runtime kinds143..147 need analyzer whitelist update from authoritative lifecycle receipt.'])
assert sha(a)==life['archive']['sha256'];dump('verification.json',r)
M=W/'metadata/tasks/T2244';M.mkdir(parents=True,exist_ok=True)
for n in ['verification.json','link-template.json']:shutil.copy2(O/n,M/n)
print('PASS6 archive members,4 source hashes/5 flags and4 resolved wrapper/real symbols; final runtime closure and NRO pending')
