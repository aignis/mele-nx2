"""Local CP fixture: neither physical Switch timing nor a Vulkan replay claim."""
import hashlib,importlib.util,json,pathlib,subprocess,sys
repo=pathlib.Path(sys.argv[1]);out=pathlib.Path(sys.argv[2]);out.mkdir(parents=True,exist_ok=True)
spec=importlib.util.spec_from_file_location('reader',repo/'scripts/t2736/read.py');reader=importlib.util.module_from_spec(spec);spec.loader.exec_module(reader)
partial=pathlib.Path('/mnt/v/masseffect/me1-sw2/out/t2797/console/me1/runs/baad86aa0ee24dd14ad4c37e39050755/885ad5f3ce60c3c8f86a86fbc76146fb/r0v3-1796374951371948448.bin.partial')
assert hashlib.sha256(partial.read_bytes()).hexdigest()=='122cb7bde4fd5184ff0746016fe4d7e658a9d78ba83754ee4142bffc9cf1afd7'
old=reader.read(partial);assert sum(e['kind']=='PACKET' for e in old['events'])==529
assert old['end']['enqueued']==554 and old['end']['reason']==1
report={'old':{'sha256':hashlib.sha256(partial.read_bytes()).hexdigest(),'packets':529,'end':old['end']},'local':[]}
exe=pathlib.Path('/tmp/me1-build/t3018/fixture');exe.parent.mkdir(parents=True,exist_ok=True)
cmd=['clang++-19','-std=c++23','-O2','-pthread','-DR0V3_TEST','-I'+str(repo/'renderer/base133/layers/01'),str(repo/'scripts/t3018/fixture.cpp'),str(repo/'runtime/switch/source/t2736/capture.cpp'),str(repo/'runtime/switch/source/t2736/profile.cpp'),str(repo/'runtime/switch/source/t2736/cpu_sample.cpp'),'-o',str(exe)]
p=subprocess.run(cmd,capture_output=True,text=True);(out/'compile.log').write_text(p.stdout+p.stderr);assert p.returncode==0,p.stderr
checksums=[]
for mode in ['saturation','timing']+['off','on']*8:
 name=f'{len(report["local"]):02}-{mode}';path=out/name
 p=subprocess.run([str(exe),str(path),mode],capture_output=True,text=True,timeout=60);(out/(name+'.log')).write_text(p.stderr+p.stdout);assert p.returncode==0,p.stderr
 row=json.loads(p.stdout);row.update(mode=mode);checksums.append(row['checksum'])
 if mode!='off':
  data=json.loads(pathlib.Path(str(path)+'.profile.json').read_text());row['profile']=data
  assert sum(f['draws'] for f in data['frames'])==3000
  assert sum(f['state_changes'] for f in data['frames'])==1500
  assert sum(f['pipelines_created'] for f in data['frames'])==3
  assert sum(f['packets'] for f in data['frames'])==3000
  assert {r['ticket'] for r in data['rows'] if r['opcode']==39}=={1,2,3}
  row['active_ns']=sum(r['ns'] for r in data['rows'])+data['unattributed_table_ns']
  row['ns_per_draw']=row['active_ns']/3000
  if mode=='saturation':
   assert data['lost_detail_chunks']>0
   raw=reader.read(pathlib.Path(str(path)+'.partial'));assert raw['end']['reason']==0 and raw['end']['frames']==3
   assert raw['end']['dropped']==data['lost_detail_chunks']
   assert not raw['accepted_diagnostic_prefix']
  if mode=='timing':
   assert row['active_ns']>=12_000_000
   assert row['ns']-row['active_ns']>=60_000_000
 report['local'].append(row)
assert len(set(checksums))==1
pairs=[]
for off,on in zip(report['local'][2::2],report['local'][3::2]):pairs.append({'off_ns':off['ns'],'on_ns':on['ns'],'ratio':on['ns']/off['ns']})
report['pairs']=pairs
path=out/'crossframe';p=subprocess.run([str(exe),str(path),'crossframe'],capture_output=True,text=True,timeout=60);assert p.returncode==0,p.stderr
data=json.loads(pathlib.Path(str(path)+'.profile.json').read_text());ns=sum(r['ns'] for r in data['rows']);assert 1_000_000<ns<25_000_000,ns
report['cross_thread_frame_stop_ns']=ns
report['limits']=['Controlled CPU producer, no real GPU or physical Switch timing.','State changes count executed Set*Reg commands, not register value differences.','Draws count emitted rasterizer draw calls, indirect commands count API calls.','Pipeline count covers graphics/compute guest pipelines, excludes helper pipelines.','Opcode 257 and ticket 0 remain explicitly unattributed; frame 3 is overflow bucket.','Measured instrumentation_ns covers aggregation internals after lock acquisition (lower bound); paired wall includes copies, writer, locking and shutdown.']
(out/'result.json').write_text(json.dumps(report,indent=2)+'\n')
print('PASS old partial 529 packets; local times, 3-frame saturation, counts, suspended time excluded, eight OFF/ON pairs')
