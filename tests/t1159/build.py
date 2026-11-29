"""Build the probe library over exact 96; never link an NRO or edit integration/me1."""
import hashlib,json,shutil,subprocess,sys,tempfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2];SRC=ROOT/'renderer/switch_videocore/slm'
OUT=Path(sys.argv[1]).resolve();OUT.mkdir(parents=True,exist_ok=False)
OLD=Path('/home/icasula/e3-t1141/out/candidate');LIB='libshadps4_videocore_sw2.a'
DK=Path('/opt/devkitpro/devkitA64/bin');AR=DK/'aarch64-none-elf-ar'
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
assert shutil.disk_usage('/mnt/c').free>20*1024**3
baseline=json.loads(Path('/mnt/v/masseffect/me1-sw2/out/t1144/input-receipt.json').read_text())
assert baseline==json.loads((OLD/'receipt.json').read_text())
assert sha(OLD/LIB)==baseline['library_sha256']
driver=Path('/opt/devkitpro/portlibs/switch2/lib/libouncevk.a')
assert sha(driver)=='7e2643ffa1db263cae45ae3d3568fbab40e6ecd25838351035a622f1b583d15e'
# Exact machine code supports the layout used by the outside observer. No driver copy is modified.
with tempfile.TemporaryDirectory() as tmp:
    subprocess.run([AR,'x',driver,'vulkan.o'],cwd=tmp,check=True)
    for name,row in json.loads((ROOT/'tests/t1149/abi-sections.json').read_text()).items():
        p=Path(tmp)/'section'
        subprocess.run([DK/'aarch64-none-elf-objcopy','--dump-section','.text.'+name+'='+str(p),Path(tmp)/'vulkan.o'],check=True)
        assert sha(p)==row['sha256'] and p.stat().st_size==row['bytes']
# Check offsets against disassembled pinned instructions, not guessed structure packing.
    def asm(name):return subprocess.check_output([DK/'aarch64-none-elf-objdump','-dr','-j','.text.'+name,Path(tmp)/'vulkan.o'],text=True)
    assert 'ldr\tx0, [x8, #6544]' in asm('nvk_device_ensure_slm')
    for token in ['#24]','#32]','#36]']:assert token in asm('nvk_slm_area_get_mem_ref')
    for token in ['#104]','#144]','#168]','#184]']:assert token in asm('nvkmd_nvgpu_native_mem_create')
tree=OUT/'tree';shutil.copytree(OLD/'tree',tree,symlinks=True)
shutil.copytree(SRC,tree/'t1149')
p=tree/'video_core/renderer_vulkan/vk_instance.cpp';s=p.read_text();s=s.replace('#include "video_core/renderer_vulkan/vk_instance.h"','#include "video_core/renderer_vulkan/vk_instance.h"\n#include "t1149/trial.h"',1)
# Generated file contains separate Switch and host versions; change the Switch branch only.
end=s.index('\n#else',s.index('bool Instance::CreateDevice()')) if '\n#else' in s[s.index('bool Instance::CreateDevice()'):] else len(s)
a=s[:end];b=s[end:]
a=a.replace('bool Instance::CreateDevice() {','bool Instance::CreateDevice() {\n    SlmTrial::Freeze();',1)
a=a.replace('    // Required\n','    if(!add_extension(VK_KHR_PIPELINE_EXECUTABLE_PROPERTIES_EXTENSION_NAME))SlmTrial::Reject("extension",91);\n    vk::PhysicalDevicePipelineExecutablePropertiesFeaturesKHR slm_features{};\n    vk::PhysicalDeviceFeatures2 slm_query{};slm_query.pNext=&slm_features;\n    physical_device.getFeatures2(&slm_query);\n    if(!slm_features.pipelineExecutableInfo)SlmTrial::Reject("feature",92);\n\n    // Required\n',1)
anchor='    auto [device_result, dev] = physical_device.createDeviceUnique(device_chain.get());'
assert a.count(anchor)==1
a=a.replace(anchor,'    slm_features.pNext=const_cast<void*>(device_chain.get().pNext);\n    device_chain.get().pNext=&slm_features;\n'+anchor)
assert a.count('    CollectToolingInfo();')==1
a=a.replace('    CollectToolingInfo();','    CollectToolingInfo();\n    SlmTrial::Run(*instance,physical_device,*device,graphics_queue,queue_family_index);')
s=a+b;p.write_text(s)
recipes=Path('/home/icasula/e1-t1024-instrumentation/out/t1024')
name='src__video_core__renderer_vulkan__vk_instance.cpp.o'
base=json.loads((recipes/(name+'.json')).read_text())
# Preserve original compilation flags; point every generated-tree include at the exact new tree.
cmd=[w.replace(str(recipes/'tree'),str(tree)) for w in base]
cmd[cmd.index('-c')+1]=str(p);cmd[cmd.index('-o')+1]=str(OUT/name);cmd[cmd.index('-MF')+1]=str(OUT/(name+'.d'))
def compile(cmd,name):
    (OUT/(name+'.json')).write_text(json.dumps(cmd))
    with (OUT/(name+'.log')).open('w') as f:subprocess.run(cmd,stdout=f,stderr=f,check=True)
objects=[] # Retain exact97 instance; only probe units are compiled.
for unit in ['hooks','wrappers','native']:
    name='t1149_'+unit+'.o';c=cmd[:];c[c.index('-c')+1]=str(tree/'t1149'/(unit+'.cpp'));c[c.index('-o')+1]=str(OUT/name);c[c.index('-MF')+1]=str(OUT/(name+'.d'));compile(c,name);objects.append(name)
# This outside-driver tap is a separate E2 input; both diagnostic wrappers remain owned here.
tap='ouncevk_channel_tap.o'
tapcmd=[str(DK/'aarch64-none-elf-gcc'),'-std=gnu11','-O2','-fPIE','-ffunction-sections','-fdata-sections','-mcpu=cortex-a78c+crypto','-mtp=soft','-mno-outline-atomics','-D__SWITCH__','-D__SWITCH2__','-DME1_T1149_SLM_PROBE=1','-I'+str(ROOT/'runtime/switch/source'),'-I/opt/devkitpro/libounce/include','-I/opt/devkitpro/libnx/include','-c',str(ROOT/'runtime/switch/source/ouncevk_channel_tap.c'),'-o',str(OUT/tap)]
compile(tapcmd,tap)
shutil.copyfile(Path('/mnt/v/masseffect/me1-sw2/out/t1149')/LIB,OUT/LIB)
subprocess.run([AR,'rs',OUT/LIB,*[OUT/n for n in objects]],check=True)
with tempfile.TemporaryDirectory() as tmp:
    subprocess.run([AR,'x',OUT/LIB],cwd=tmp,check=True)
    members={p.name:sha(p) for p in Path(tmp).iterdir()}
assert {n for n in baseline['members'] if members[n]!=baseline['members'][n]}=={'src__video_core__renderer_vulkan__vk_instance.cpp.o'}
assert set(members)-set(baseline['members'])==set(objects)
assert sha(driver)=='7e2643ffa1db263cae45ae3d3568fbab40e6ecd25838351035a622f1b583d15e'
receipt=dict(task='T1159 (diagnostico control A)',source_commit=subprocess.check_output(['git','-C',ROOT,'rev-parse','HEAD'],text=True).strip(),
 base96_library_sha256=baseline['library_sha256'],driver_sha256=sha(driver),library_sha256=sha(OUT/LIB),rebuilt=objects,members=members,
 files={str(p.relative_to(tree)):sha(p) for p in tree.rglob('*') if p.is_file() and (str(p.relative_to(tree)).startswith('t1149/') or p.name=='vk_instance.cpp')},
 tap_object_sha256=sha(OUT/tap),tap_source_sha256=sha(ROOT/'runtime/switch/source/ouncevk_channel_tap.c'),probe_only=True,guest_always_disabled=True,native_evidence='pending physical reviewed probe',
 link_wrap=['malloc','calloc','realloc','aligned_alloc','free','nvIoctl','nvIoctl2','nvIoctl3'])
prior=json.loads(Path('/mnt/v/masseffect/me1-sw2/out/t1149/receipt.json').read_text())
assert set(members)==set(prior['members'])
assert {n for n in members if members[n]!=prior['members'][n]}=={'t1149_hooks.o','t1149_native.o'}
assert sha(OUT/tap)==prior['tap_object_sha256']
receipt.update(diagnostics_only=True,arm_B_disabled=True,changed_from97=['t1149_hooks.o','t1149_native.o'])
(OUT/'receipt.json').write_text(json.dumps(receipt,indent=2)+'\n')
print('PASS',receipt['library_sha256'],len(members),'members; only hooks/native changed from97; driver/tap intact')
