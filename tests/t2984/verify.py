from pathlib import Path
import sys,json,hashlib,subprocess,zipfile
out=Path(sys.argv[1]);g=['git','--git-dir=/mnt/v/masseffect/me1-sw2/.git'];r=json.loads((out/'receipt.json').read_text());commit=subprocess.check_output([*g,'rev-parse',r['commit']],text=True).strip();checks=[]
for n in ['tests/t2984/run.py','tests/t2984/bank.cpp','runtime/cpp/atexit_registry.cpp','runtime/cpp/hle_reentry.cpp']:
 b=subprocess.check_output([*g,'show',commit+':'+n]);h=hashlib.sha256(b).hexdigest();assert h==r['inputs'][n];checks.append(dict(path=n,sha256=h,match=True))
traces=[]
for name in ['entry-16777219','entry-1000000000']:
 lines=(out/(name+'.log')).read_text().splitlines();boundary=next(l for l in lines if l.startswith('T2984_BOUNDARY'));assert 'reason=third constructor returned pc=74 entered=3 returned=2' in boundary
 cpu=next(l for l in lines if l.startswith('CPU '));assert 'rsp=2faffb8' in cpu
 pending=[l for l in lines if l.startswith('BOUNDARY_PENDING')];assert len(pending)==4
 steps=[l for l in lines if l.startswith('THIRD_STEP')];writes=[l for l in lines if l.startswith('MEM_CHANGE')];assert any('pc=96c0e3' in l for l in writes)
 assert any('pc=96c0c6' in l for l in steps) and any('pc=96c0db' in l for l in steps)
 lookups=[l for l in lines if l.startswith('VIRTUAL_LOOKUP')];returns=[l for l in lines if l.startswith('VIRTUAL_RETURN')];assert len(lookups)==len(returns)==32
 assert sum(l.startswith('VIRTUAL_ENTRY_PASS') for l in lines)==32
 assert all('slot=224ab48 target=8e7e90' in l for l in lookups)
 assert any('pc=9b3180 arg=0 dso=2600080' in l for l in pending)
 tree=(out/'source/tree.cpp').read_text();body=tree[tree.index('case 0x96c0c6ULL:'):tree.index('case 0x96c0c9ULL:')];assert 'uint64_t call_target = MEM_U64(ctx->rax + 0x30ULL);' in body and 'ctx->rip = call_target;' in body

 traces.append(dict(name=name,boundary=boundary,cpu=cpu,pending=pending,steps=len(steps),changed_byte_writes=len(writes),virtual_lookups=lookups,virtual_returns=returns,post_helper_steps=[l for l in steps if int(l.split()[1].split('=')[1],16) in [0x96c0db,0x96c0e3,0x96c0e6,0x96c0c0,0x96c0c3,0x96c0c6,0x8e7e90]]))
with zipfile.ZipFile(out/'traces.zip','w',zipfile.ZIP_DEFLATED) as z:
 for n in ['entry-16777219.log','entry-1000000000.log']:z.write(out/n,n)
e=dict(task='T2984',compiled_commit=commit,artifact_root=str(out),status=r['status'],binary_sha256=r['binary_sha256'],source_blob_checks=checks,virtual_identity=json.loads((out/'helper-identity.json').read_text()),traces=traces,trace_archive_sha256=hashlib.sha256((out/'traces.zip').read_bytes()).hexdigest(),limits=['Boundary stops at entry to PC 0x74 before generic CTOR_RETURN bookkeeping: returned=2 counts prior constructors; THIRD_RETURN_PASS certifies the third return.', 'Only naturally reached initialization branches accredited; alternative virtual callbacks not exercised.','Store observer covers CheckedMemory writes and generated memcpy guest stores. Changed-byte events only; identical-value stores omitted. Existing __cxa_atexit provider reused for fourth pending callback.','Inherited guard fixture, deferred scheduler; no complete boot or Switch validation. F4 parity remains limited to first constructor HLE slice.'])
(out/'evidence.json').write_text(json.dumps(e,indent=2)+'\n');print(json.dumps(dict(status=e['status'],traces=[dict(name=t['name'],steps=t['steps'],changed_byte_writes=t['changed_byte_writes']) for t in traces])))
