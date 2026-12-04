from pathlib import Path
import sys,json,hashlib,subprocess,re,struct,zipfile
out=Path(sys.argv[1]);g=['git','--git-dir=/mnt/v/masseffect/me1-sw2/.git'];r=json.loads((out/'receipt.json').read_text());commit=r['commit'];checks=[]
for n in ['tests/t2989/run.py','tests/t2989/bank.cpp','tests/t2989/compose.py','runtime/cpp/atexit_registry.cpp','runtime/cpp/hle_reentry.cpp']:
 b=subprocess.check_output([*g,'show',commit+':'+n]);h=hashlib.sha256(b).hexdigest();assert h==r['inputs'][n];checks.append(dict(path=n,sha256=h,match=True))
composition=json.loads((out/'composition.json').read_text())
for row in composition['compositions']:
 source=Path('/mnt/v/masseffect/me1-sw2/out/t2873/generated')/row['chunk'];assert hashlib.sha256(source.read_bytes()).hexdigest()==row['chunk_sha256']
assert hashlib.sha256((out/'source/tree.cpp').read_bytes()).hexdigest()==r['inputs']['tree.cpp']
reloc=dict(struct.iter_unpack('<QQ',(out/'relocations.bin').read_bytes()));traces=[]
for name in ['entry-16777219','entry-1000000000']:
 lines=(out/(name+'.log')).read_text().splitlines();enters=[];returns=[]
 def fields(line):return dict(re.findall(r'(\w+)=([0-9a-f]+)(?= |$)',line))
 for l in lines:
  if l.startswith('CTOR_ENTER '):
   f=fields(l);assert int(f['ordinal'])==len(enters)+1;assert reloc[int(f['slot'],16)]==int(f['target'],16);assert int(f['slot'],16)==0x2645538-8*len(enters);enters.append(f)
  if l.startswith('CTOR_RETURN '):
   f=fields(l);assert int(f['ordinal'])==len(returns)+1;entry=enters[len(returns)];assert f['slot']==entry['slot'] and f['target']==entry['target'] and f['pc']=='74' and f['rsp']=='2faffb8';assert int(f['new_callbacks'])==int(f['pending'])-int(entry['pending']);returns.append(f)
 boundary=next(l for l in lines if l.startswith('T2989_BOUNDARY'));cpu=next(l for l in lines if l.startswith('CPU '));pending=[l for l in lines if l.startswith('BOUNDARY_PENDING')]
 assert len(returns)==20 and len(enters)==21
 assert 'reason=unresolved real import pc=1cf4e80' in boundary and len(pending)==19
 assert 'rdi=8 ' in cpu and 'rsp=2faf8a0 ' in cpu
 assert any(l.startswith('BOUNDARY_STACK address=2faf8a0 value=6bbb89') for l in lines)
 inputs=[l for l in lines if l.startswith('WCSLEN_INPUT ')];results=[l for l in lines if l.startswith('WCSLEN_RESULT ')];resumes=[l for l in lines if l.startswith('WCSLEN_RETURN_PASS ')]
 assert inputs and len(inputs)==len(results)==len(resumes)
 for inp,res in zip(inputs,results):
  f=fields(inp);v=fields(res);raw=bytes.fromhex(f['bytes']);units=struct.unpack('<'+'H'*(len(raw)//2),raw)
  assert units[-1]==0 and all(units[:-1]);assert len(units)-1==int(f['units'])==int(v['units'])==int(v['result'])
  assert f['resume']==v['resume']=='6bbb60' and f['pending']==v['pending']=='19'
 assert 'address=1e3276e' in inputs[0]
 unresolved=next(l for l in lines if l.startswith('UNRESOLVED_IMPORT'));assert 'nid=gQX+4GDQjpM name=malloc binding=1 slot=259ae50' in unresolved
 assert len(pending)==int(fields(boundary)['pending'])
 assert int(returns[1]['rax'],16)==int(name.split('-')[1])
 assert int(fields(boundary)['returned'])==len(returns) and int(fields(boundary)['entered'])==len(enters)
 assert len(pending)>=int(returns[-1]['pending'])
 traces.append(dict(name=name,boundary=boundary,unresolved_import=unresolved,wcslen_inputs=inputs,wcslen_results=results,wcslen_resumes=resumes,cpu=cpu,pending=pending,constructors_entered=enters,constructors_returned=returns,changed_byte_writes=sum(l.startswith('MEM_CHANGE') for l in lines)))
assert traces[0]['wcslen_inputs']==traces[1]['wcslen_inputs']
assert traces[0]['wcslen_results']==traces[1]['wcslen_results']
assert traces[0]['constructors_entered']==traces[1]['constructors_entered']
# Second constructor returns the selected frequency; compare other RAX values exactly.
def comparable(rows):return [{k:v for k,v in row.items() if not(k=='rax' and row['ordinal']=='2')} for row in rows]
assert comparable(traces[0]['constructors_returned'])==comparable(traces[1]['constructors_returned'])
with zipfile.ZipFile(out/'traces.zip','w',zipfile.ZIP_DEFLATED) as z:
 for n in ['entry-16777219.log','entry-1000000000.log']:z.write(out/n,n)
e=dict(task='T2989',compiled_commit=commit,artifact_root=str(out),status=r['status'],binary_sha256=r['binary_sha256'],source_blob_checks=checks,composition=json.loads((out/'composition.json').read_text()),traces=traces,trace_archive_sha256=hashlib.sha256((out/'traces.zip').read_bytes()).hexdigest(),limits=['Only dynamically reached paths accredited; compose.py reuses existing PC cases without ISA implementation or native fallback.','HLE allowlist retained. Existing atexit registry accepts observed arguments; callbacks are registered, never invoked.','Inherited guard fixture and deferred scheduler; no complete boot or Switch validation. F4 parity remains limited to first constructor HLE slice.','Store observer covers generated CheckedMemory writes and memcpy guest stores; identical byte stores omitted.'])
(out/'evidence.json').write_text(json.dumps(e,indent=2)+'\n');print(json.dumps(dict(status=e['status'],traces=[dict(name=t['name'],completed=len(t['constructors_returned']),boundary=t['boundary']) for t in traces])))
