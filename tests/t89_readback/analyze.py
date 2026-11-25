from pathlib import Path
import json,sys,hashlib,re,collections
bank=Path(sys.argv[1]);out=Path(sys.argv[2]);out.mkdir(exist_ok=True)
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest();binary=sha(bank/'replay')
ref=Path('/home/icasula/e3-t77-bank-20261125a/stages-001');t88=Path('/home/icasula/e3-t88-bank/instrumented')
def shaders(rd):
 result={}
 for p in (rd/'user-data').rglob('*.spv'):
  b=p.read_bytes();start=b.index(bytes.fromhex('03022307'));result[p.name]=hashlib.sha256(b[start:]).hexdigest()
 return result
reference_shaders=shaders(ref)
rows=[]
for rd in sorted(bank.glob('run-q-*')):
 f=rd/'numeric.json'
 if f.exists():r=json.loads(f.read_text())
 else:
  log=(rd/'replay.log').read_text()
  if 'Unhandled access violation' not in log:continue
  # Initial repeated run stopped on shell SIGTRAP before run.py wrote JSON.
  r={'config':'q:10,0,0,3','directory':str(rd),'binary_sha256':binary,'exit_code':133,'samples':{}}
 if r['binary_sha256']!=binary:continue
 r.setdefault('exit_code',0)
 log=(rd/'replay.log').read_text();stream=[]
 for phase,d,slot,off,size,h in re.findall(r'T89_STREAM ([a-z-]+) d=(\d+) slot=(\d+) offset=(\d+) size=(\d+) hash=([0-9a-f]+)',log):stream.append({'phase':phase,'dispatch':int(d),'slot':int(slot),'offset':int(off),'bytes':int(size),'FNV64':h})
 r['stream_buffers']=stream;r['log_sha256']=sha(rd/'replay.log')
 before={x['slot']:x for x in stream if x['phase']=='before'};after={x['slot']:x for x in stream if x['phase'] in ('finish-only','after-finish','after-obtain')}
 assert before.keys()==after.keys() and before
 assert all(before[k]['FNV64']==after[k]['FNV64'] for k in before)
 r['mapped_stream_bytes_unchanged']=True
 sh=shaders(rd);r['shader_SHA256']=sh
 assert all(reference_shaders[k]==v for k,v in sh.items())
 if r['exit_code']==0:
  d10=r['samples']['d10-image1-59d81800.bin'];pre=r['samples']['d10-queued-before-image1-59d81800.bin']
  assert pre['centers']=={'303':{'U':0,'V':0},'302':{'U':0,'V':0}}
  expected=ref if r['config'].endswith((',0',',1')) else t88
  assert r['final_RGBA_sha256']==sha(expected/'present-0.rgba')
  assert d10['sha256']==sha(expected/'d10-image1-59d81800.bin')
 else:
  r['faults']=[l for l in log.splitlines() if 'Unhandled access violation' in l]
 rows.append(r)
assert len([r for r in rows if r['config'].endswith(',0')])>=3
assert len([r for r in rows if r['config'].endswith(',3')])>=3
# Compare whole before-d10 resources and final pixels for the successful pair.
a=next(r for r in rows if r['config'].endswith(',0') and not r['exit_code']);b=next(r for r in rows if r['config'].endswith(',3') and not r['exit_code'])
for filename,entry in a['samples'].items():
 if 'queued-before' in filename:assert entry['sha256']==b['samples'][filename]['sha256']
x=Path(a['directory'],'present-0.rgba').read_bytes();y=Path(b['directory'],'present-0.rgba').read_bytes()
pair={'only_active_mutation':'scheduler.Finish() after Rasterizer::BindResources and before Pipeline::BindResources for d10','config_A':a['config'],'config_B':b['config'],'binary_sha256':binary,'final_A':a['final_RGBA_sha256'],'final_B':b['final_RGBA_sha256'],'changed_pixels':sum(x[i:i+4]!=y[i:i+4] for i in range(0,len(x),4)),'max_delta':max(abs(v-w) for v,w in zip(x,y)),'same_shader_modules':True,'same_complete_pre_d10_planes':True}
summary={}
for cfg in sorted({r['config'] for r in rows}):
 rs=[r for r in rows if r['config']==cfg];summary[cfg]={'runs':len(rs),'exit_codes':dict(collections.Counter(str(r['exit_code']) for r in rs)),'successful_final_hashes':dict(collections.Counter(r['final_RGBA_sha256'] for r in rs if not r['exit_code']))}
result={'pair':pair,'repeat_summary':summary,'runs':rows,'QEMU_runs':0,'bank_source_sha256':sha(bank/'rasterizer.cpp')}
(out/'results.json').write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(pair,indent=2));print(json.dumps(summary,indent=2))
