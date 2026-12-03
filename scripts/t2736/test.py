"""Frozen directed extensions of T2559 fixture (controlled CP, not real GPU replay)."""
from pathlib import Path
import subprocess,sys,json,importlib.util,shutil,tempfile,struct
R=Path(sys.argv[1]);O=Path(sys.argv[2]);B=Path(tempfile.mkdtemp(prefix='t2736-tests-',dir='/tmp/me1-build'));O.mkdir(parents=True,exist_ok=True)
spec=importlib.util.spec_from_file_location('r0v3',R/'scripts/t2736/read.py');reader=importlib.util.module_from_spec(spec);spec.loader.exec_module(reader)
rows=[]
for mode,san in [('plain',[]),('asan-ubsan',['-fsanitize=address,undefined'])]:
 exe=B/mode;cmd=['clang++-19','-std=c++23','-O1','-g','-pthread','-DR0V3_TEST',*san,'-I'+str(R/'renderer/base133/layers/01'),str(R/'scripts/t2736/fixture.cpp'),str(R/'runtime/switch/source/t2736/capture.cpp'),'-o',str(exe)]
 p=subprocess.run(cmd,capture_output=True,text=True);(O/(mode+'-compile.log')).write_text(p.stdout+p.stderr);assert p.returncode==0,p.stderr
 for fixture in ['normal','external','invalid','budget','source_bound','overflow']:
  path=B/(mode+'-'+fixture);p=subprocess.run([str(exe),str(path),fixture],capture_output=True,text=True,timeout=60);(O/(mode+'-'+fixture+'.log')).write_text(p.stdout+p.stderr);assert p.returncode==0,p.stdout+p.stderr
  file=Path(str(path)+'.partial');result=reader.read(file);shutil.copyfile(file,O/file.name)
  if fixture=='normal':
   assert result['accepted_diagnostic_prefix'],result['errors'];assert result['end']['frames']==3
   packets=[e for e in result['events']if e['kind']=='PACKET'];assert len(packets)==10
   leaves=[e for e in packets if e['route']==0 and len(e['stream_version']['path'])==2];assert [int.from_bytes(bytes.fromhex(e['payload_hex'])[4:8],'little')for e in leaves]==[0xaaaa,0xbbbb]
   sends=[e for e in result['events']if e['kind']=='SEND'and e['route']==1];assert [int.from_bytes(bytes.fromhex(e['payload_hex'])[4:8],'little')for e in sends]==[0x1111,0x2222]
   assert [e['binding']['ticket']for e in leaves]==[1,2]
   producers=[e for e in result['events']if e['kind']=='GPU_RECORD'];assert [struct.unpack('<4Q',bytes.fromhex(e['payload_hex']))[2]for e in producers]==[0xaaaa,0xbbbb]
   assert all(e['effective_packet_version'] and e['aux']==1 for e in producers)
   ce_leaves=[e for e in packets if e['route']==1 and len(e['stream_version']['path'])==2];assert [int.from_bytes(bytes.fromhex(e['payload_hex'])[4:8],'little')for e in ce_leaves]==[0x3333,0x4444]
   # Header/payload corruption and abrupt termination are explicitly rejected.
   truncated=O/(mode+'-interrupted.partial');truncated.write_bytes(file.read_bytes()[:-100]);assert not reader.read(truncated)['accepted_diagnostic_prefix']
   corrupt=O/(mode+'-corrupt.partial');d=bytearray(file.read_bytes());d[288]^=1;corrupt.write_bytes(d);assert not reader.read(corrupt)['accepted_diagnostic_prefix']
  elif fixture=='external':
   assert result['accepted_diagnostic_prefix'],result['errors'];packet=next(e for e in result['events']if e['kind']=='PACKET');assert packet['binding']['ticket'] is None and packet['binding']['queue_id']==3 and packet['packet_guest_va'] is None
  else:
   assert not result['accepted_diagnostic_prefix'];expected={'invalid':6,'budget':3,'source_bound':5,'overflow':1}[fixture];assert result['end']['reason']==expected,result
   if fixture=='invalid':assert any(e['kind']=='PACKET'and e['payload_hex']=='00000040'for e in result['events'])
  rows.append(dict(mode=mode,fixture=fixture,status='PASS',end=result['end'],errors=result['errors'],events=len(result['events'])));print(mode,fixture,'PASS',flush=True)
(O/'tests.json').write_text(json.dumps(dict(task='T2736',scope='CONTROLLED_CP_FIXTURES_NOT_VULKAN_REPLAY',tests=rows),indent=2)+'\n')
