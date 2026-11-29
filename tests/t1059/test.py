from pathlib import Path
import subprocess,json,sys,time
R=Path(__file__).resolve().parents[2];O=R/'out/t1059';T=O/'tree';N=Path('/home/icasula/e2-t73-offline-reader/out/t985/decoder-state')
(O/'fixture-include').mkdir(exist_ok=True)
import shutil
shutil.copy2(R/'renderer/switch_videocore/include/t1059_shader_capture.h',O/'fixture-include/t1059_shader_capture.h')
s=(T/'video_core/renderer_vulkan/vk_pipeline_serialization.cpp').read_text();a=s.index('namespace Shader {');b=s.index('} // namespace Shader',a)+len('} // namespace Shader');(O/'serializers.inc').write_text(s[a:b])
build=json.loads((N/'build.json').read_text());cmd=build['compile'];cmd=[x.replace('/home/icasula/e2-t73-offline-reader/out/t985/decoder-state',str(O)) for x in cmd]
cmd[1:1]=['-DT1059_TEST_IO','-D__SWITCH__','-I'+str(O/'fixture-include'),'-I'+str(T),'-I'+str(O),'-include',str(T/'t8_guest_memory.h')];cmd[cmd.index('-c')+1]=str(R/'tests/t1059/fixture.cpp');cmd[cmd.index('-o')+1]=str(O/'fixture.o')
with (O/'test-build.log').open('w') as log:subprocess.run(cmd,stdout=log,stderr=log,check=True)
link=['/usr/bin/clang++-19','-stdlib=libc++','-fexperimental-library','-Wl,--gc-sections',str(O/'fixture.o'),'-o',str(O/'fixture')]
with (O/'test-link.log').open('w') as log:subprocess.run(link,stdout=log,stderr=log,check=True)
fixture=O/('fixture-output-'+str(time.time_ns()));subprocess.run([str(O/'fixture'),str(fixture)],check=True)
sys.path.insert(0,str(R/'tests/t1059'));from validate import validate
result=validate(fixture/'shader-input-0',N/'decode');print(result)
(O/'test-result.json').write_text(json.dumps(result,indent=2))

# Same destination478 shader serializer definitions as T985's tested decoder.
old=Path('/home/icasula/e2-t73-offline-reader/out/t73/pc-current/include/video_core/renderer_vulkan/vk_pipeline_serialization.cpp').read_text();a=old.index('namespace Shader {');b=old.index('} // namespace Shader',a)+len('} // namespace Shader')
assert (O/'serializers.inc').read_text()==old[a:b], 'T985 destination serializer mismatch'
import shutil,hashlib
for i in range(1,12):assert not (fixture/('shader-input-'+str(i))/'complete').exists()
negatives=[]
for label in ['missing-complete','hash-tamper','truncated-meta','wrong-run']:
 d=fixture/label;shutil.copytree(fixture/'shader-input-0',d)
 if label=='missing-complete':(d/'complete').unlink()
 if label=='hash-tamper':(d/'inputs').write_bytes((d/'inputs').read_bytes()+b'x')
 if label=='truncated-meta':
  (d/'meta478').write_bytes((d/'meta478').read_bytes()[:16]);data=(d/'inputs').read_bytes();meta=(d/'meta478').read_bytes();(d/'hashes').write_text('T1059-v1 sha1\ninputs '+hashlib.sha1(data).hexdigest()+'\nmeta478 '+hashlib.sha1(meta).hexdigest()+'\n')
 try:validate(d,N/'decode',run='wrong' if label=='wrong-run' else None)
 except (AssertionError,ValueError,OSError,subprocess.CalledProcessError):negatives.append(label)
 else:raise AssertionError('negative accepted: '+label)
result['negatives']=negatives;result['capture_negatives']=11
(O/'test-result.json').write_text(json.dumps(result,indent=2));print('PASS',negatives)
