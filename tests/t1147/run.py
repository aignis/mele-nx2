"""Host semantics and fail-stop tests, NOT native SLM acceptance. Fresh output required."""
from pathlib import Path
import hashlib,json,os,subprocess,sys
ROOT=Path(__file__).resolve().parents[2]
OUT=Path(sys.argv[1]).resolve();OUT.mkdir(parents=True,exist_ok=False)
TOOLS=Path(os.environ.get('T1147_TOOLS',ROOT/'out/tools/root/usr/bin'))
TEST=ROOT/'tests/t1147'
def run(args,**kw):
    return subprocess.run(list(map(str,args)),check=True,text=True,capture_output=True,**kw)
for name in ('control','private'):
    run([TOOLS/'glslangValidator','-V','-Os',TEST/(name+'.comp'),'-o',OUT/(name+'.spv')])
    run([TOOLS/'spirv-val','--target-env','vulkan1.0',OUT/(name+'.spv')])
    run([TOOLS/'spirv-dis',OUT/(name+'.spv'),'-o',OUT/(name+'.spvasm')])
private=(OUT/'private.spvasm').read_text();control=(OUT/'control.spvasm').read_text()
assert 'OpTypeArray %uint %uint_64' in private
assert '%scratch = OpVariable' in private and ' Function' in private
assert 'OpAccessChain %_ptr_Function_uint %scratch' in private
assert '%scratch' not in control
# These prove only optimized SPIR-V function storage, never SASS/SLM.
args=['g++','-std=c++17','-O2','-Wall','-Wextra','-Wno-missing-field-initializers',TEST/'trial.cpp',TEST/'faults.cpp','-lvulkan','-o',OUT/'trial']
args += ['-Wl,--wrap='+s for s in ('vkAllocateMemory','vkMapMemory','vkWaitForFences','vkInvalidateMappedMemoryRanges')]
build=run(args);(OUT/'build.log').write_text(build.stdout+build.stderr)
env=dict(os.environ,VK_ICD_FILENAMES='/usr/share/vulkan/icd.d/lvp_icd.json',MESA_SHADER_CACHE_DISABLE='true');env.pop('T1147_FAULT',None)
rows=[]
for index,arm in enumerate('ABBA'):
    proc=run([OUT/'trial',arm,OUT/'control.spv',OUT/'private.spv'],env=env,timeout=20)
    assert 'native_SLM=UNPROVEN' in proc.stdout
    rows.append(dict(case=f'{index}-{arm}',returncode=proc.returncode,stdout=proc.stdout,stderr=proc.stderr))
for arm in 'AB':
    for fault,where,result in [('oom','memory',-2),('lost','final wait',-4),('timeout','final wait',2),('incorrect','incorrect output',0)]:
        proc=subprocess.run([OUT/'trial',arm,OUT/'control.spv',OUT/'private.spv'],env=dict(env,T1147_FAULT=fault),text=True,capture_output=True,timeout=20)
        assert proc.returncode==1 and f'ABORT step={where} result={result};' in proc.stderr,(fault,proc)
        assert ('OUTPUT_INVALIDATE' in proc.stderr)==(fault=='incorrect')
        assert 'PASS' not in proc.stdout
        rows.append(dict(case=f'{arm}-{fault}',returncode=proc.returncode,stdout=proc.stdout,stderr=proc.stderr))
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
receipt=json.loads(Path('/mnt/v/masseffect/me1-sw2/out/t1144/input-receipt.json').read_text())
assert receipt['source_commit']=='1760546064c09e2ca13fc9b2fd979cb768833273'
assert receipt['library_sha256']==sha(Path('/home/icasula/e3-t1141/out/candidate/libshadps4_videocore_sw2.a'))
result=dict(task='T1147 (verificaci?n de SLM)',host_semantics='PASS',native_acceptance='BLOCKED',
    base96_library_sha256=receipt['library_sha256'],source_private_bytes_per_lane=256,lanes=32,groups=1,
    max_additional_bytes=32*1024**2,timeout_ns=5000000000,
    native_slm_size=None,native_local_instructions=None,effective_backing_address=None,effective_backing_size=None,
    no_candidate_library=True,no_nro=True,tests=rows,
    files={str(p.relative_to(ROOT)):sha(p) for p in TEST.iterdir() if p.is_file()},
    artifacts={p.name:sha(p) for p in OUT.iterdir() if p.is_file()},
    tools={name:sha(TOOLS/name) for name in ['glslangValidator','spirv-val','spirv-dis']},
    compiler=run(['g++','--version']).stdout.splitlines()[0],
    warning='lavapipe output and SPIR-V storage are not proof of native SLM, native addresses or the 32 MiB bound')
(OUT/'result.json').write_text(json.dumps(result,indent=2)+'\n')
print('PASS 4 AB/BA semantic runs and 8 fail-stop cases; BLOCKED native SLM: no library released')
