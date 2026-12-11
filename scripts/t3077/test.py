from pathlib import Path
import subprocess,json,sys,importlib.util,time,hashlib
W=Path(__file__).resolve().parents[2];O=Path('/mnt/v/masseffect/me1-sw2/out/t3077')/str(time.time_ns());O.mkdir(parents=True,exist_ok=True);B=Path('/tmp/me1-build/t3077');B.mkdir(parents=True,exist_ok=True)
cmd=['clang++-19','-std=c++23','-O1','-g','-pthread','-DR0V3_TEST','-fsanitize=address,undefined','-I'+str(W/'renderer/base133/layers/01'),str(W/'scripts/t3077/fixture.cpp'),*[str(W/'runtime/switch/source/t2736'/p) for p in ['capture.cpp','profile.cpp','cpu_sample.cpp']],'-o',str(B/'fixture')]
p=subprocess.run(cmd,capture_output=True,text=True);(O/'compile.log').write_text(p.stdout+p.stderr);assert p.returncode==0,p.stderr
p=subprocess.run([str(B/'fixture'),str(O/'admission.bin')],capture_output=True,text=True,timeout=60);(O/'bank.log').write_text(p.stdout+p.stderr);assert p.returncode==0,p.stderr
spec=importlib.util.spec_from_file_location('reader',W/'scripts/t3077/read.py');r=importlib.util.module_from_spec(spec);spec.loader.exec_module(r)
x=r.read(str(O/'admission.bin.partial'));(O/'analysis.json').write_text(json.dumps(x,indent=2)+'\n')
assert x['submits']==4 and x['eligible']==2
first,second,clip,dep=x['rows'];assert first['frame']==second['frame']==1 and first['id']!=second['id'] and [first['ticket'],second['ticket']]==[1,2]
assert first['streams'][0]['sha256']!=second['streams'][0]['sha256']
assert clip['captured_bytes']<clip['admitted_bytes'] and 'capture_clipped' in clip['wait_reasons'] and not clip['eligible']
assert dep['dependencies']['asc_seen']==dep['dependencies']['external_gfx_seen']==1 and not dep['eligible']
# Integrity negatives: physically cut stream and payload corruption are never accepted.
b=(O/'admission.bin.partial').read_bytes()
for label,raw in [('truncated',b[:-1]),('corrupt',b[:300]+bytes([b[300]^1])+b[301:])]:
 path=O/(label+'.bin');path.write_bytes(raw)
 try:r.read(path)
 except (AssertionError,ValueError):pass
 else:raise AssertionError(label+' accepted')
p=subprocess.run([str(B/'fixture'),str(O/'missing-scene.bin'),'missing'],capture_output=True,text=True,timeout=60);(O/'missing-scene.log').write_text(p.stdout+p.stderr);assert p.returncode==0
missing=r.read(O/'missing-scene.bin.partial');assert missing['submits']==4 and missing['eligible']==0 and all('scene_witness_missing_or_invalid' in row['wait_reasons'] for row in missing['rows'])
p=subprocess.run([str(B/'fixture'),str(O/'loss.bin'),'loss'],capture_output=True,text=True,timeout=60);(O/'loss.log').write_text(p.stdout+p.stderr);assert p.returncode==0
try:r.read(O/'loss.bin.partial')
except AssertionError as e:assert 'lossy transport' in str(e)
else:raise AssertionError('loss accepted')
print('PASS: 4 calls, same-frame tickets1/2 distinct; 2 eligible; capped and external-dependent records rejected; cut/corrupt transport rejected')
result=dict(task='T3077',status='PASS_LOCAL_CAPTURE_AND_READER',directory=str(O),compile=cmd,submits=4,eligible=2,scope='Real T2004 queue and R0V3 writer; controlled CP ticket allocator, not Horizon or GPU',capture_sha256=hashlib.sha256(b).hexdigest(),cut_and_corrupt_rejected=True,missing_scene_rejected=True,lossy_transport_rejected=True)
(O/'result.json').write_text(json.dumps(result,indent=2)+'\n');(O.parent/'latest.json').write_text(json.dumps(result,indent=2)+'\n')
