"""Bind independent ELF, compile receipts, root regression and bounded device evidence."""
from pathlib import Path
import hashlib,json,subprocess,re
R=Path('V:/masseffect/me1-sw2');W=Path('V:/masseffect/wt-e1-native-compose');O=R/'out/t1938-thor-savedata'
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
m=json.loads((O/'manifest.json').read_text());run=json.loads((O/'startup-proof.json').read_text());test=json.loads((O/'roots-test.json').read_text())
assert test['status']=='PASS_ROOT_ISOLATION_QEMU'
assert sha(O/'lift-host-thor133-t1938')==m['binary']['sha256']==run['binary_sha256']
assert not run['fatal_lines'],run['fatal_lines']
assert 'ME1_PAD_SCRIPT' not in run['environment'] and 'ME1_SAMPLE_MS' not in run['environment']
log=(O/'device/startup.log').read_text(encoding='utf-8',errors='replace')
roots=[x for x in log.splitlines() if x.startswith('T1938_ROOTS ')]
assert len(roots)==1 and 'save_rc=0 app_rc=0' in roots[0],roots
assert run['environment']['ME1_T1938_RUN_ROOT']+'/savedata' in roots[0]
assert 'HOST_PATCH_IMPORTS rc=0' in log and 'HOST_ENTRY _fn_0x80' in log
checks=[]
for n in ['main','sw_libc_shims','platform']:
 rec=json.loads((O/(n+'-receipt.json')).read_text());assert rec['compile_returncode']==0
 assert sha(O/(n+'.o'))==rec['object']['sha256']
 for x in rec['sources']+rec['headers']:
  b=subprocess.check_output(['git','-C',str(W),'show',x['commit']+':'+x['git_path']]);actual=hashlib.sha256(b).hexdigest()
  assert actual==x['git_blob_sha256']==x['sha256_before']==x['sha256_after'],x
  checks.append(dict(path=x['git_path'],commit=x['commit'],sha256=actual))
saves=[x for x in log.splitlines() if x.startswith('T1938_HLE sceSaveData')]
pads=[x for x in log.splitlines() if x.startswith('T1938_HLE scePad')]
record=dict(task='T1938',status='PARTIAL_DIAGNOSTIC_INTEGRATED',ELF=m['binary'],link_manifest_sha256=sha(O/'manifest.json'),startup_proof_sha256=sha(O/'startup-proof.json'),roots_test_sha256=sha(O/'roots-test.json'),compiled_source_blob_checks=checks,roots=roots,savedata_calls=saves,pad_call_count=len(pads),pad_buffer_count=sum(x.startswith('T1938_PAD_BUFFER') for x in log.splitlines()),savedata_initialization=[x for x in saves if re.match(r'T1938_HLE sceSaveDataInitialize[23]? ',x)],stop_reason=run['stop_reason'],returncode=run['returncode'],corpus_count=len(m['corpus']),table_count=len(m['tables133']),LR16=m['provider_substitutions'],provider_symbols=m['provider_symbols'],claims=dict(menu=False,save_load=False,Normandy=False),limits=['Inherited corpus retained and verified by hash, not rebuilt source-to-object','No real saves accessed; every run owns a new empty directory','No dialog response or scripted navigation; SubmitFlip is not a menu criterion','No renderer, sampling, clocks, NRO or physical Switch equivalence'])
record['artifacts']=[dict(path=str(p.relative_to(O)),sha256=sha(p),bytes=p.stat().st_size) for p in sorted(O.rglob('*')) if p.is_file() and p.name!='delivery.json']
(O/'delivery.json').write_text(json.dumps(record,indent=2)+'\n');print('INTEGRATED',len(saves),'savedata calls',len(pads),'pad calls',run['returncode'],run['stop_reason'])
