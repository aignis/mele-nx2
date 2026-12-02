"""Build the existing query-only Vulkan probe with installed Android NDK and run via ADB."""
import argparse
import datetime
import hashlib
import json
from pathlib import Path
import subprocess

p=argparse.ArgumentParser()
p.add_argument('--ndk',required=True)
p.add_argument('--adb',required=True)
p.add_argument('--serial',default='ff1a3e43')
p.add_argument('--out',required=True)
a=p.parse_args()
o=Path(a.out);o.mkdir(parents=True,exist_ok=True)
records=[]
def run(cmd):
    r=subprocess.run([str(x) for x in cmd],capture_output=True,timeout=90)
    records.append(dict(command=[str(x) for x in cmd],rc=r.returncode,
        stdout=r.stdout.decode(errors='replace'),stderr=r.stderr.decode(errors='replace')))
    (o/'commands.json').write_text(json.dumps(records,indent=2)+'\n')
    if r.returncode: raise RuntimeError(records[-1])
    return r.stdout
def adb(*args): return run([a.adb,'-s',a.serial,*args]).decode()
def sha(path): return hashlib.sha256(path.read_bytes()).hexdigest()
commit=run(['git','rev-parse','HEAD']).decode().strip()
source=run(['git','show',commit+':renderer/probe/vulkan_probe.c'])
s=o/'vulkan_probe.c';s.write_bytes(source)
assert sha(s)==hashlib.sha256(source).hexdigest()
ndk=Path(a.ndk);tool=ndk/'toolchains/llvm/prebuilt/windows-x86_64'
compiler=tool/'bin/clang.exe';exe=o/'vulkan-probe-aarch64-android'
version=run([compiler,'--version']).decode()
cmd=[compiler,'--target=aarch64-linux-android28','-std=c11','-O2','-Wall','-Wextra','-Werror','-pedantic',s,'-lvulkan','-o',exe]
run(cmd)
elf=run([tool/'bin/llvm-readelf.exe','-h','-l',exe]).decode()
(o/'elf.txt').write_text(elf)
assert '/system/bin/linker64' in elf and 'AArch64' in elf
remote='/data/local/tmp/me1-t2114-vulkan-'+sha(exe)[:12]
adb('push',str(exe),remote)
adb('shell','chmod 700 '+remote)
remote_hash=adb('shell','sha256sum '+remote).split()[0]
assert remote_hash==sha(exe)
reports=[]
keys=['robustBufferAccess2','robustImageAccess2','nullDescriptor','vertexAttributeInstanceRateDivisor']
for i in range(2):
    raw=adb('shell',remote)
    (o/f'query-{i}.json').write_text(raw)
    reports.append(json.loads(raw))
devices=reports[0]['devices']
assert len(devices)==1
bits={k:devices[0]['features'][k] for k in keys}
assert bits=={k:reports[1]['devices'][0]['features'][k] for k in keys}
assert all(isinstance(v,bool) for v in bits.values())
receipt=dict(task='T2114',utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),
    repository_commit=commit,source_path='renderer/probe/vulkan_probe.c',source_sha256=sha(s),
    compiler=str(compiler),compiler_sha256=sha(compiler),compiler_version=version,
    ndk=(ndk/'source.properties').read_text(),
    header_sha256=sha(tool/'sysroot/usr/include/vulkan/vulkan_core.h'),
    binary_sha256=sha(exe),remote=remote,remote_sha256=remote_hash,
    device=devices[0]['name'],bits=bits,repeat_identical=True,
    method='Existing query-only renderer/probe/vulkan_probe.c; vkGetPhysicalDeviceFeatures2 pNext chain with VkPhysicalDeviceRobustness2FeaturesEXT and VkPhysicalDeviceVertexAttributeDivisorFeaturesEXT; each guarded by advertised extension.',
    existing_tools='cmd gpu help exposes vkjson only; T2108 vkjson lacks both extension structures; no vulkaninfo found in PATH or checked conventional paths. Existing repository probe extended, not duplicated.',
    status='PASS_FOUR_REQUIRED_FEATURE_BITS' if all(bits.values()) else 'GPU_REQUIRED_FEATURE_UNSUPPORTED',
    limitations='No logical device/surface/swapchain/rendering test. T2108/T2109 Linux ABI/WSI blockers remain. Probe copied only into /data/local/tmp; no package installation or system configuration.',
    artifacts={n:sha(o/n) for n in ['query-0.json','query-1.json','elf.txt','commands.json']})
(o/'receipt.json').write_text(json.dumps(receipt,indent=2)+'\n')
print(json.dumps(dict(device=receipt['device'],bits=bits,status=receipt['status']),indent=2))
