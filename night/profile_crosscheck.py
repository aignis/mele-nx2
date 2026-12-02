import json,csv,gzip,struct,mmap,bisect,hashlib,collections,re,datetime
from pathlib import Path
ROOT=Path.cwd()
def sha(p):
 h=hashlib.sha256()
 with open(p,'rb') as f:
  for b in iter(lambda:f.read(8*1024*1024),b''):h.update(b)
 return h.hexdigest()
def readelf(p):
 f=open(p,'rb');m=mmap.mmap(f.fileno(),0,access=mmap.ACCESS_READ)
 shoff=struct.unpack_from('<Q',m,40)[0];es,num=struct.unpack_from('<HH',m,58)
 sh=[struct.unpack_from('<IIQQQQIIQQ',m,shoff+i*es) for i in range(num)]
 return f,m,sh
runs={};wanted=set();rows={}
for run in ['capture01','capture02']:
 rows[run]=list(csv.DictReader(open(f'out/t1189/{run}/sampled-pcs.csv')))
 wanted.update(r['guest_function'] for r in rows[run] if r['guest_function'])
func_counts={k:collections.Counter() for k in wanted};object_ranges={};found=set()
receipt=json.load(open('out/barriers133/corpus/transform-receipts.json'))
for ob in receipt['transformed_objects']:
 path=Path(ob['transformed_path']);f,m,sh=readelf(path);syms=[]
 for sec in sh:
  if sec[1]!=2:continue
  strings=sh[sec[6]];st=m[strings[4]:strings[4]+strings[5]]
  for pos in range(sec[4],sec[4]+sec[5],sec[9]):
   no,info,other,idx,val,size=struct.unpack_from('<IBBHQQ',m,pos)
   if no and info>>4==1:
    end=st.find(b'\0',no);name=st[no:end].decode(errors='replace')
    if name.startswith('_fn_0x') and idx<len(sh):syms.append((val,name,sh[idx][5]))
 syms.sort();object_ranges[ob['object']]=syms
 found.update(name for _,name,_ in syms if name in wanted)
 m.close();f.close()
keys={ob:[v[0] for v in syms] for ob,syms in object_ranges.items()}
for r in csv.DictReader(gzip.open('out/barriers133/corpus/offsets.tsv.gz','rt'),delimiter='\t'):
 ob=r['object'];off=int(r['sec_offset_hex'],16);syms=object_ranges[ob];ix=bisect.bisect_right(keys[ob],off)-1
 if ix>=0:
  name=syms[ix][1]
  if name in wanted:func_counts[name][r['category']]+=1
# Historical ELF maps sampled PCs to actual opcodes; does not transfer PCs to 133.
f,m,sh=readelf('out/t1189/reference84-arm64');phoff=struct.unpack_from('<Q',m,32)[0];pes,pnum=struct.unpack_from('<HH',m,54)
loads=[struct.unpack_from('<IIQQQQQQ',m,phoff+i*pes) for i in range(pnum)]
def word(pc):
 for ty,flags,off,va,pa,fs,ms,align in loads:
  if ty==1 and va<=pc<va+fs-3:return struct.unpack_from('<I',m,off+pc-va)[0]
 return None
for run,rr in rows.items():
 attr=json.load(open(f'out/t1189/{run}/attribution.json'));total=sum(int(r['samples']) for r in rr);guest=sum(int(r['samples']) for r in rr if r['guest_function']);matched=sum(int(r['samples']) for r in rr if r['guest_function'] in found)
 cls=collections.Counter();unc=0;direct=0;perfunc=collections.Counter()
 for r in rr:
  n=int(r['samples']);name=r['guest_function'];counts=func_counts.get(name,{})
  if any(k.startswith('uncond_') for k in counts):unc+=n
  for k in counts:cls[k]+=n
  if name:perfunc[name]+=n
  w=word(int(r['host_pc'],16))
  if w is not None and w&0xfffff0ff==0xd50330bf:direct+=n
 ts=[int(v) for v in re.findall(r'^  time: (\d+)',Path(f'out/t1189/{run}/samples.txt').read_text(),re.M)]
 runs[run]={'samples':total,'receipt_samples':attr['total_samples'],'csv_count_matches':total==attr['total_samples'],'lost_reported':attr['lost'],'interval_first_last_sample_ns':[min(ts),max(ts)],'span_seconds':attr['profile_span_seconds'],'principal_tid':attr['principal_tid'],'guest_function_attributed_samples':guest,'guest_function_attributed_fraction':guest/total,'matched_133_function_samples':matched,'matched_133_fraction_of_guest_samples':matched/guest,'samples_in_functions_with_unconditional_DMB_in_133':unc,'fraction_process_in_functions_with_unconditional_DMB_in_133':unc/total,'fraction_guest_in_functions_with_unconditional_DMB_in_133':unc/guest,'overlapping_class_function_samples':dict(cls),'direct_historical_DMB_PC_samples':direct,'direct_historical_DMB_PC_fraction':direct/total,'per_guest_function_samples':dict(perfunc)}
m.close();f.close()
old=json.load(open('out/t1189/receipt.json'))['artifacts'];checks={}
for rel in ['reference84-arm64','symbols.txt','plan.json','conclusions.json','capture01/sampled-pcs.csv','capture02/sampled-pcs.csv','capture01/samples.txt','capture02/samples.txt','capture01/attribution.json','capture02/attribution.json']:
 digest=sha(Path('out/t1189')/rel);checks[rel]={'sha256':digest,'receipt_match':digest==old.get(rel)}
inv=json.load(open('out/133-memory-order-inventory/report.json'));compose=json.load(open('out/barriers133/compose-corpus.json'))
limits=['The 2.5738798856% evidence is native Thor/Android reference84 with mock video_core and silent audio, not physical Switch 2 Normandy or ELF133.','Function-name correlation across builds is semantic-address correlation, not binary equivalence or a measured 133 workload.','Class membership samples overlap; a sampled function may contain many classes and may never execute a given DMB site. Unconditional describes emitted access sequence, not every function path.','PC samples at historical DMB instructions are sampling residency, not barrier execution counts or removable time. No precise-event guarantee and no stall attribution.','The CSV dictionary maps historical host PCs to guest function/block and effective object. No historical host PC is applied to ELF133.','All-process denominator includes observer, kernel and waits; principal-thread game time and FPS cannot be inferred.','Static density cannot be used as dynamic frequency or cycle cost. QEMU counts and target Thor calibration remain pending.']
report={'task':'T1735 (correlaci?n de perfil)','generated_utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),'status':'HISTORICAL_THOR_PROFILE_VALID_SWITCH_PROFILE_NOT_ESTABLISHED','requested_2_57_percent_profile':{'path':'out/t1189','runs':['capture01','capture02'],'platform':'Android 13 native ARM64 (Thor)','reference':'84 f3d2e32abe4d41d9b773c97bcdeef722beaf7c57','binary_sha256':checks['reference84-arm64']['sha256'],'configuration_path':'out/t1189/plan.json','sample_event':'cpu-clock','nominal_hz':199,'nominal_duration_seconds':50,'selected_region':'0x604110..0x604299','selected_full_percent':[432/16784*100,420/17018*100],'quiet35s_percent':[297/11336*100,297/11503*100],'renderer':'mock','audio':'silent'},'evidence_checks':checks,'dictionary':{'path':'out/t1189/symbols.txt','sample_maps':['out/t1189/capture01/sampled-pcs.csv','out/t1189/capture02/sampled-pcs.csv'],'guest_functions_sampled':len(wanted),'guest_functions_present_in_transformed133_objects':len(found),'unmatched_functions':sorted(wanted-found)},'reference_133':inv['inputs'],'static_133_classes':compose['counts']['selected_structural_breakdown'],'inputs_sha256':{p:sha(p) for p in ['out/133-memory-order-inventory/report.json','out/barriers133/compose-corpus.json','out/barriers133/corpus/offsets.tsv.gz','out/barriers133/corpus/transform-receipts.json']},'runs':runs,'per_function_133_DMB_classes':{k:dict(v) for k,v in func_counts.items()},'limits':limits,'reproduction':'python out/night-20261201/profile_crosscheck.py','new_experiments':False}
Path('out/night-20261201/profile-crosscheck.json').write_text(json.dumps(report,indent=2)+'\n')
est={'task':'T1735 (estimaci?n inicial)','status':'NO_DEFENSIBLE_SWITCH_SPEEDUP_YET','source':'out/night-20261201/profile-crosscheck.json','formula':{'time_reduction':'r = affected_main_thread_time_fraction * removable_fraction_of_that_time','speedup':'S = 1 / (1 - r)','five_percent_speedup_requires_time_reduction':1-1/1.05,'warning':'Function-presence fractions and static instruction fractions are not affected removable time.'},'historical_selected_region_only':{'all_process_time_reduction_ceiling':[420/17018,432/16784],'hypothetical_speedup_ceiling':[1/(1-420/17018),1/(1-432/16784)],'applicability':'Only eliminating selected region self CPU cost in historical Thor workload; not a bound for all barriers, main thread, wall time or FPS.'},'candidates':{k:{'expected_time_reduction':None,'expected_speedup':None,'range':None,'meets_5_percent_gate':False,'reason':'Insufficient dynamic frequency, per-class cost and Switch main-thread workload attribution.'} for k in ['139_stack','140_all_corpus','141_private_context','142_lifter']},'pending':['QEMU executed instruction/barrier counts by class and workload, never QEMU timing','Thor target and per-class cost calibration with exact binary/CPU/configuration','Validated Switch Normandy main-thread time attribution and representative interval','Private-context exclusivity result for 141','Exact changed-site and conservative-path coverage for 142'],'assumptions':['No extrapolation from reference84 mock-renderer Thor process occupancy to Switch133 game FPS.','No invented percentage or point estimate to clear the 5% gate.'],'limits':limits}
Path('out/night-20261201/estimates.json').write_text(json.dumps(est,indent=2)+'\n')
print(json.dumps({'status':report['status'],'hash_checks_pass':all(x['receipt_match'] for x in checks.values()),'functions':[len(wanted),len(found)],'runs':{k:{a:b for a,b in v.items() if a not in ['per_guest_function_samples','overlapping_class_function_samples']} for k,v in runs.items()}},indent=2))
