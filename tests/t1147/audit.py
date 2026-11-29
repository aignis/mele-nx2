"""Reproduce the evidence barrier without modifying/compiling the driver or renderer."""
from pathlib import Path
import concurrent.futures,hashlib,json,subprocess,sys,urllib.request
ROOT=Path(__file__).resolve().parents[2];TEST=ROOT/'tests/t1147'
OUT=Path(sys.argv[1]).resolve();OUT.mkdir(parents=True,exist_ok=False)
contract=json.loads((TEST/'source-contract.json').read_text())
def fetch(item):
    path,expected=item
    data=urllib.request.urlopen('https://raw.githubusercontent.com/ouncebrew/ouncevk/'+contract['commit']+'/'+path).read()
    assert hashlib.sha256(data).hexdigest()==expected['sha256']
    assert hashlib.sha1(b'blob '+str(len(data)).encode()+b'\0'+data).hexdigest()==expected['git_blob']
    (OUT/Path(path).name).write_bytes(data)
list(concurrent.futures.ThreadPoolExecutor().map(fetch,contract['files'].items()))
source=lambda n:(OUT/(n+'.c')).read_text()
assert 'if (qs->slm.mem)' in source('nvk_queue') # Existing null-backing guard is retained.
assert 'qs->slm.mem->va->addr' in source('nvk_queue')
assert 'qs->slm.mem->size_B' in source('nvk_queue')
assert 'size = bytes_per_tpc * pdev->info.tpc_count' in source('nvk_device')
assert 'shader->info.slm_size' in source('nvk_cmd_buffer')
nm=subprocess.check_output(['/opt/devkitpro/devkitA64/bin/aarch64-none-elf-nm','-A','/opt/devkitpro/portlibs/switch2/lib/libouncevk.a'],text=True,stderr=subprocess.DEVNULL)
slm_symbols=[s for s in nm.splitlines() if s.endswith((' nvk_device_ensure_slm',' nvk_slm_area_get_mem_ref'))]
assert len(slm_symbols)==2 and all(' t ' in s for s in slm_symbols)
driver=Path('/opt/devkitpro/portlibs/switch2/lib/libouncevk.a')
assert hashlib.sha256(driver.read_bytes()).hexdigest()=='7e2643ffa1db263cae45ae3d3568fbab40e6ecd25838351035a622f1b583d15e'
report=dict(status='BLOCKED',driver_commit=contract['commit'],driver_sha256=hashlib.sha256(driver.read_bytes()).hexdigest(),
    functions_local=slm_symbols,
    missing=['Native assembly of frozen private.spv showing local loads AND stores',
             'Native control SLM size zero and private SLM size positive',
             'Pre-dispatch backing allocation/VA/size and topology, associated with the actual queue state and QMD',
             'Bound on peak additional allocation including replacement backing, pipelines and resources',
             'Internal SLM allocation failure observability: nvk_cmd_bind_shaders ignores ensure_slm VkResult'],
    frozen=dict(source_bytes_per_lane=256,lanes=32,groups=1,max_additional_bytes=33554432),
    limits=['No native driver execution; local symbols alone do not prove that external observation is impossible.',
            'No library or NRO. A future CPU queue observer could unblock this without replacing the driver.'])
(OUT/'blocker.json').write_text(json.dumps(report,indent=2)+'\n')
print('BLOCKED: source pinned, guard retained, driver unchanged; native proof and memory bound absent')
