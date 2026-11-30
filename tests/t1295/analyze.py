"""Read-only run110 analysis. Run: python3 tests/t1295/analyze.py [--out DIR]."""
from pathlib import Path
import argparse,hashlib,json,re,csv,subprocess,collections,importlib.util,shutil
p=argparse.ArgumentParser();p.add_argument('--root',type=Path,default=Path('/mnt/v/masseffect/me1-sw2'));p.add_argument('--out',type=Path);p.add_argument('--source-root',type=Path,default=Path(__file__).resolve().parents[2]);a=p.parse_args()
T=Path(__file__).resolve().parent;A=a.root/'out';I=A/'t1294-run110';C=A/'t1283-compose110';O=a.out or A/'t1295';O.mkdir(parents=True,exist_ok=True)
def sha(p):
 h=hashlib.sha256()
 with p.open('rb') as f:
  for b in iter(lambda:f.read(4*1024*1024),b''):h.update(b)
 return h.hexdigest()
def save(name,obj): (O/name).write_text(json.dumps(obj,indent=2)+'\n')
def csvout(name,rows):
 if not rows:return
 with (O/name).open('w',newline='') as f:
  w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
originals={str(p.relative_to(I)):sha(p) for p in I.rglob('*') if p.is_file()}
rr=json.loads((I/'receipt.json').read_text());cr=json.loads((C/'receipt.json').read_text());assert not rr['errors']
checks=[]
for f in rr['files']:
 q=I/f['local'];assert sha(q)==f['sha256'] and q.stat().st_size==f['bytes']==f['size_before']==f['size_after'] and f['stable'];checks.append(f['local'])
for n,v in cr['artifacts'].items():assert sha(C/n)==v['sha256'] and (C/n).stat().st_size==v['bytes']
nro=C/'110-profiler-transfer-ME1.nro';elf=C/'110-profiler-transfer-ME1-nx2.elf'
with nro.open('rb') as f:f.seek(0x40);bid=f.read(16).hex()
assert bid==rr['build']==cr['identity']['profiler_build_id']
ids={};texts={}
for f in rr['files']:
 if f['local'].endswith('.log') or f['local']=='session.partial':
  text=(I/f['local']).read_text(errors='replace');texts[f['local']]=text
  pairs=set(re.findall(r'build=([0-9a-f]{32}) run=([0-9a-f]{32})',text));assert all(b==bid and r==rr['run'] for b,r in pairs);ids[f['local']]=sorted(pairs)
(O/'reference').mkdir(exist_ok=True);config=cr['configuration']|{'delay_seconds':cr['configuration']['delay_from_bind_seconds']}
(O/'reference/configuration.json').write_text(json.dumps(config));(O/'reference/identity.json').write_text(json.dumps(dict(build_id=bid,nro=cr['artifacts'][nro.name],elf=cr['artifacts'][elf.name])))
spec=importlib.util.spec_from_file_location('existing_decoder',T/'decoder.py');d=importlib.util.module_from_spec(spec);spec.loader.exec_module(d);d.HERE=O
wire=(I/'guest-functions.bin').read_bytes();r=d.analyze(wire);h=r['configuration'];f=r['footer'];samples=r['samples']
assert r['complete'] and r['footer_valid'] and not r['errors'] and not r['invalid_records'] and not r['unparsed_bytes']
assert all(v['matches'] for v in r['reference_configuration_comparison'].values())
assert f['ticks']==len(samples)==len({s['ns'] for s in samples}) and f['state']==3 and f['reason']==0 and f['lost']==0
assert all(s['thread']==h['owner'] for s in samples) and h['owner']
assert len({(s['fiber'],s['generation']) for s in samples})==1
# Verify decoder rejects truncation and a damaged commit, without changing the original.
assert not d.analyze(wire[:-1])['complete']
bad=bytearray(wire);bad[144]=0;assert not d.analyze(bytes(bad))['complete']
# Effective NRO symbols establish that every attributed address is a known guest entry.
nm='/opt/devkitpro/devkitA64/bin/aarch64-none-elf-nm'
v=subprocess.run([nm,'--defined-only',str(elf)],text=True,capture_output=True,check=True)
symbols={int(m[2],16):int(m[1],16) for line in v.stdout.splitlines() if (m:=re.fullmatch(r'([0-9a-f]+) [tT] _fn_0x([0-9a-f]+)',line))}
valid=[s for s in samples if s['attributed']];assert valid and all(s['function'] in symbols for s in valid)
# Record payload provenance; core matches E1 and immutable bridge/capture match 107.
arc=C/'evidence/libguest_profiler_switch.a';payload=json.loads((C/'evidence/payload.json').read_text())
assert sha(arc) in payload['archives'].values()
ar='/opt/devkitpro/devkitA64/bin/aarch64-none-elf-ar';members={}
refrecipe=json.loads((A/'t1281/e2-recipe.json').read_text());assert sha(arc)==refrecipe['archive']['candidate_sha256']
for n in ['profiler.c.o','bridge.S.o','capture.c.o','switch_capture.c.o']:
 data=subprocess.check_output([ar,'p',str(arc),n]);members[n]=hashlib.sha256(data).hexdigest()
 assert members[n]==sha(A/'t1281/library'/n)
# The source confirms ready follows successful activate/bind; wire only holds the top frame.
core=a.source_root/'runtime/switch/profiler/profiler.c';adapter=a.source_root/'runtime/switch/profiler/switch_capture.c'
assert 's.function=f->stack[f->depth-1].fn' in core.read_text()
src=adapter.read_text();assert src.index('int rc=pf_activate')<src.index('if(pc_bind')<src.index('atomic_store_explicit(&ready,1')
def ranked(rows,region=False):
 c=collections.Counter((s['function']//0x100000*0x100000 if region else s['function']) for s in rows if s['attributed'])
 return [dict(address=hex(k),label=(hex(k)+'-'+hex(k+0x100000) if region else '_fn_'+hex(k)),samples=n,percent_all_samples=100*n/len(rows),percent_attributed_samples=100*n/sum(c.values()),inclusive_samples=None,inclusive_status='not reconstructible; no stack in wire',elf_symbol=(None if region else hex(symbols[k]))) for k,n in sorted(c.items(),key=lambda kv:(-kv[1],kv[0]))]
functions=ranked(samples);regions=ranked(samples,True);assert sum(x['samples'] for x in functions)==sum(x['samples'] for x in regions)==len(valid)
coverage=[dict(state=k,samples=n,percent_all=100*n/len(samples)) for k,n in r['coverage'].items()]
timeline=[]
for line in texts['t8-telemetry.log'].splitlines():
 if ' SAMPLER ' not in line:continue
 vals={}
 for k,v in re.findall(r'(\w+)=([^ ]+)',line):vals.setdefault(k,v)
 tick=int(vals['tick']);timeline.append(dict(tick_ms=tick,from_bind_s=tick/1000-h['guest_ns']/1e9,frames=int(vals['frames']),game_ms=float(vals['game_ms']),gpu_ms=float(vals['gpu_ms']),game_cpu_ms=int(vals['game_cpu_ms'])))
last_telemetry_ms=max(int(x) for x in re.findall(r'(?:^| )(?:ms|tick)=(\d+)',texts['t8-telemetry.log'],re.M))
segments=[]
for lo,hi in [(210,250),(250,255)]:
 ss=[s for s in samples if lo<=(s['ns']-h['guest_ns'])/1e9<hi]
 segments.append(dict(from_bind_s=[lo,hi],samples=len(ss),coverage=dict(collections.Counter(s['state'] for s in ss)),top_own=ranked(ss)[:10],scene='Inferred split only: assumes user 4:10 stopwatch origin equals bind; no scene marker'))
em=texts['emergency.log'];alltext='\n'.join(texts.values());rejects=[x for x in em.splitlines() if 'profiler.bind.' in x]
assert not rejects
run_end='RUN_END' in alltext
apm=[int(x) for x in re.findall(r'OVERLAY APM ts=(\d+)',em)]
summary=dict(task='T1295 (analisis fisico profiler 110)',status='VALID_SEALED_CAPTURE_PARTIAL_ATTRIBUTION',identity=dict(build=bid,run=rr['run'],nro_sha256=sha(nro),elf_sha256=sha(elf),logs=ids,receipt_files_verified=checks,limitation='External identity through exact NRO build ID, same run journals and receipt. Capture ABI has no build hash or checksum; it cannot prove cryptographic capture-to-binary binding.'),integrity=dict(complete=r['complete'],bytes=len(wire),blocks=r['committed_blocks'],records=len(samples),unparsed=r['unparsed_bytes'],footer_state=f['state'],footer_reason=f['reason'],decoder_negative_controls='truncated footer and corrupt block rejected'),owner=dict(token=hex(h['owner']),all_samples_match=True,fiber_generation=sorted(set((s['fiber'],s['generation']) for s in samples)),known_guest_functions=len(functions),attribution='Effective adapter binds principal native TLS token; all samples match it, and valid functions resolve to effective ELF guest entries.',limitation='No UI token nor OS thread ID in physical wire; cannot independently compare physical UI/guest tokens. QEMU transfer and effective payload provenance supply supporting evidence.'),timing=dict(bind_ns=h['guest_ns'],planned_start_ns=h['start_ns'],actual_start_ns=f['actual_start_ns'],end_ns=f['end_ns'],start_from_bind_s=(f['actual_start_ns']-h['guest_ns'])/1e9,end_from_bind_s=(f['end_ns']-h['guest_ns'])/1e9,actual_duration_s=(f['end_ns']-f['actual_start_ns'])/1e9,start_lateness_ms=(f['actual_start_ns']-h['start_ns'])/1e6,observed_rate_hz=r['timing']['observed_distinct_timestamp_intervals_hz'],apm_minus_bind_ms=[(x-h['guest_ns'])/1e6 for x in apm],last_sampler_from_bind_s=timeline[-1]['from_bind_s'],last_telemetry_from_bind_s=last_telemetry_ms/1000-h['guest_ns']/1e9,telemetry_after_capture_end_s=last_telemetry_ms/1000-f['end_ns']/1e9),sampling=dict(ticks=f['ticks'],missed=f['missed'],lost=f['lost'],valid=len(valid),unattributed=len(samples)-len(valid),coverage=coverage,unknown_records=sum(n for k,n in r['coverage'].items() if k.startswith('UNKNOWN')),rejections_through_capture_end=0,rejection_basis='Exact core increments global lost on every conflict/capacity rejection; footer lost=0 and no principal rejection journal. Separate physical reason counters are absent; after-window hook rejections cannot be excluded.',missed_note='4396 actual ticks + 103 reported missed = 4499; nominal window is 4500 periods. Final ~14 ms tail is terminated before skip accounting. No buffered record loss; sampling is not exactly 100 effective Hz.'),closure=dict(profiler='PC_COMPLETE / PC_NORMAL; full footer validated independently of .bin extension',run_end_present=run_end,session_file='session.partial',conclusion='Telemetry continues past capture; no normal session RUN_END. User closure at six minutes is consistent with final telemetry near 361 s, but closure mechanism and crash-free ten minutes are not proven.'),scene=dict(user_shepard_seconds=250,user_close_seconds=360,conditional_shepard_overlap_seconds=5,assessment='Window 210-255 s overlaps only final ~5 s after reported Shepard arrival at 4:10 IF stopwatch and bind share an origin. APM is close to bind but is not a scene marker. Initial window may contain loading/cutscene/transition; no independent Shepard timestamp.',segments=segments),occupancy=dict(method='Each VALID top frame counted once. Disjoint 1 MiB guest address buckets; neither stack depth nor multiple ancestors are summed. Raw sample shares, not time weighted.',functions=functions,regions=regions,inclusive_available=False,inclusive_reason='PfSample serializes only top function and depth. No complete stack/event history. Inclusive function or region ranking cannot be inferred from depth or a static callgraph.',CPU_active_per_function_available=False,exact_ms_per_frame_available=False,unknown='HLE, BUSY and PENDING are kept unattributed and never distributed among guest functions.'),next_measurable_points=['Attribute the dominant HLE interval to existing import/producer/wait counters on the same monotonic clock; do not infer active CPU from residence.','For later scene-specific analysis, obtain a scene timestamp aligned to bind; this capture is mostly before the reported Shepard arrival.','Inclusive analysis requires complete stack snapshots or loss-checked event history, deduplicating functions/regions per sample; existing top-only wire cannot supply it.','Relate disjoint producer CPU/wait deltas to actual frame-count deltas over a verified scene interval before discussing ms/frame.'],effective_payload=dict(archive_sha256=sha(arc),members=members,core_source_sha256=sha(core),adapter_source_sha256=sha(adapter)),originals_unchanged=True)
assert not run_end
save('reproduce.json',dict(command=['python3',str(Path(__file__).resolve()),'--source-root',str(a.source_root),'--root',str(a.root),'--out',str(O)],source_commit=subprocess.check_output(['git','-C',str(a.source_root),'rev-parse','HEAD'],text=True).strip(),decoder_sha256=sha(T/'decoder.py')))
save('verification.json',summary);save('decoded110.json',r);save('input-sha256.json',originals)
csvout('functions-own.csv',functions);csvout('regions-own.csv',regions);csvout('coverage.csv',coverage);csvout('timeline.csv',timeline)
csvout('samples.csv',[{k:v for k,v in s.items() if k!='issues'} for s in samples])
assert originals=={str(p.relative_to(I)):sha(p) for p in I.rglob('*') if p.is_file()}
shutil.copy2(T/'analyze.py',O/'analyze.py');shutil.copy2(T/'decoder.py',O/'decoder.py')
save('SHA256SUMS.json',{str(p.relative_to(O)):sha(p) for p in O.rglob('*') if p.is_file() and p.name!='SHA256SUMS.json' and '__pycache__' not in p.parts})
print(json.dumps({k:summary[k] for k in ['status','owner','timing','sampling','closure']},indent=2));print('TOP OWN',functions[:5]);print('TOP REGIONS',regions[:5])
