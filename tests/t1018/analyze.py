import json,csv,collections,struct,hashlib,re
from pathlib import Path
R=Path(__file__).resolve().parents[2];W=Path('/mnt/v/masseffect/me1-sw2/out/t1018')
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
build=json.loads((R/'out/t1018/build.json').read_text());cases=[]
for v in ['A','B']:
 d=W/('p03'+v);result=json.loads((d/'result.json').read_text());execution=json.loads((d/'execution.json').read_text());device=d/'device'
 assert result['sealed'] and result['complete'] and not result['faults'] and len(result['principal'])==2
 assert result['stop_reason']=='intentional_after_seal'
 assert execution['binary_sha256']==build['variants'][v]['binary_sha256']
 assert execution['environment']['ME1_FAST_HLE']=='1'
 rows=list(csv.DictReader((device/'t1018.tsv').open(),delimiter='\t'));raw=(device/'t1018-regs.bin').read_bytes();assert len(raw)==800*len(rows)
 for i,row in enumerate(rows):
  x=struct.unpack_from('<36Q',raw,i*800)
  for field,reg in [('rdi',24),('rsi',23),('rdx',22),('rsp0',26)]:assert x[reg]==int(row[field],16)
  assert int(row['rsp1'],16)-int(row['rsp0'],16)==8
  assert row['retvalid']=='1'
 line=next(l for l in (device/'startup.log').read_text().splitlines() if l.startswith('T1018_STATE '))
 counters={k:int(n) for k,n in re.findall(r'(rows|lost|unbalanced|pending|failed_reads|io_error)=(\d+)',line)}
 assert counters['rows']==len(rows) and counters['io_error']==0
 assert counters['unbalanced']==0 and counters['pending']==0
 cases.append(dict(variant=v,attempt=d.name,rows=len(rows),counters=counters,classes=dict(collections.Counter({'indeterminate':sum(x['class']=='0' for x in rows if x['kind']!='2'),'useful':sum(x['class']=='1' for x in rows),'zero_observed':sum(x['class']=='2' for x in rows)})),target_classes=dict(collections.Counter(x['site']+':'+x['class'] for x in rows if x['kind']!='2')),hle_paths=dict(collections.Counter('slow' if x['slow']=='1' else 'fast' for x in rows if x['kind']=='2')),hle_top=[dict(name=n,path=p,result=r,samples=c) for (n,p,r),c in collections.Counter((x['name'],'slow' if x['slow']=='1' else 'fast',x['result']) for x in rows if x['kind']=='2').most_common(20)],virtual_targets=dict(collections.Counter(x['target'] for x in rows if x['kind']=='0')),evidence_sha256={p.name:sha(p) for p in [device/'t1018.tsv',device/'t1018-regs.bin',device/'startup.log']}))
# Diagnose repeated entry versus repeated input. Kinds are analyzed separately:
# virtual calls can contain a reader call and must never be added as independent bytes.
for case in cases:
 rows=list(csv.DictReader((W/case['attempt']/'device/t1018.tsv').open(),delimiter='\t'))
 repetition=[]
 for kind,target,cursor in [('0','6da3a0','a8'),('0','1619f30','b0'),('1','0','b0')]:
  selected=sorted((x for x in rows if x['kind']==kind and x['target']==target),key=lambda x:int(x['seq']))
  if not selected:continue
  keys=collections.Counter((x['object'],x[cursor+'_0'],x['rdx']) for x in selected)
  repetition.append(dict(kind=kind,resolved_target=target,cursor_offset='0xa8' if cursor=='a8' else '0xb0',samples=len(selected),first_cursor=int(selected[0][cursor+'_0']),last_cursor=int(selected[-1][cursor+'_1']),full_requested_delta=sum(int(x[cursor+'_1'])-int(x[cursor+'_0'])==int(x['rdx'],16) for x in selected),zero_delta=sum(int(x[cursor+'_1'])==int(x[cursor+'_0']) for x in selected),zero_request=sum(int(x['rdx'],16)==0 for x in selected),sampled_backsteps=sum(int(y[cursor+'_0'])<int(x[cursor+'_1']) for x,y in zip(selected,selected[1:])),duplicate_object_start_size=sum(n-1 for n in keys.values()),requested_sizes=dict(collections.Counter(str(int(x['rdx'],16)) for x in selected))))
 case['repetition']=repetition
analysis=dict(task='T1018',cases=cases,classification={'useful':'Observed positive cursor delta bounded by positive requested bytes: +a8 for resolved virtual 6da3a0, +b0 for reader 1619f30. Not a timing claim.','zero_observed':'Same validated known reader cursor and tracked state across completed sampled call; not proof of no hidden work or polling.','indeterminate':'Unrecognized layout, invalid/unstable read, nonpositive request, or ambiguous delta. Unknown methods never inherit known reader interpretation.'},limits=['Instrumentation changes execution; no performance comparison or optimization selection.','Double equal reads reject observed changes but do not establish race-free snapshots or global consistency.','Window is principal TLS, 30 inclusive to 150 exclusive at existing checkpoints; incomplete/lost events are explicit.','Strides: virtual 256, reader 16, shim 256; first bounded quota per kind, no unbiased population estimate.','Strict T999 signatures remain diagnostic, not certified work equivalence.'])
analysis['diagnosis']={
 'repeated_function':'B repeatedly enters buffered reader 0x1619f30, mostly requesting 2 or 4 bytes. 0x736500 forwards virtual reads to 0x6da3a0 and, in B, 0x1619f30.',
 'state_change':'Every retained positive reader request advances its validated cursor by exactly the requested bytes: object+0xb0 for 1619f30 and object+0xa8 for resolved 6da3a0. No duplicate object/start/size tuple within each sampled path.',
 'zero_progress':'Zero positive-request no-progress calls observed. The two indeterminate calls request zero bytes; both leave the memory-reader cursor unchanged. Unit fixtures separately verify the zero-progress classifier.',
 'correction_justified':'Correct benchmark work-equivalence assumptions: flip30 begins at memory-reader cursor128180 in A versus3396510 in B, and only B reaches the second file-reader object during this window. A flip-defined interval cannot by itself certify equal CPU work. Add object/resource identity plus cursor/phase checkpoints before selecting a runtime optimization.',
 'runtime_correction':'None justified by this capture: it does not show a stuck reader, redundant reread, or invalid wake. Do not skip reads or remove synchronization on this evidence.',
 'remaining_cause':'Why T984 changes phase/work per flip remains unresolved; distinguishing scheduling opportunity from an earlier load-state divergence requires correlated resource/phase checkpoints. Memory-reader backsteps26(A)/33(B) occur between samples, so these captures do not identify their seek callers or prove they are redundant.',
 'limits':'First per-kind bounded quotas and sampling can miss repeated ranges or internal waits. No performance or full-game-equivalence claim.'}
(W/'analysis.json').write_text(json.dumps(analysis,indent=2)+'\n');print(json.dumps([dict(variant=c['variant'],rows=c['rows'],counters=c['counters'],classes=c['classes']) for c in cases],indent=2))
