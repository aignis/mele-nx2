"""Read-only Thor Vulkan/WSI inventory; does not launch or modify CPU bank."""
import argparse
import datetime
import hashlib
import json
from pathlib import Path
import subprocess

p = argparse.ArgumentParser()
p.add_argument('--adb', required=True)
p.add_argument('--serial', default='ff1a3e43')
p.add_argument('--out', required=True)
a = p.parse_args()
out = Path(a.out)
out.mkdir(parents=True, exist_ok=True)
records = []

def shell(command):
    r = subprocess.run([a.adb, '-s', a.serial, 'shell', command],
                       capture_output=True, text=True, timeout=60)
    records.append(dict(command=command, rc=r.returncode,
                        stdout=r.stdout, stderr=r.stderr))
    return r.stdout

identity = shell('uname -a; id; getprop ro.product.model; getprop ro.build.version.release')
raw = shell('cmd gpu vkjson')
j = json.loads(raw)
environment = shell('ls -l /system/lib64/libvulkan.so /vendor/lib64/hw/vulkan*.so /system/bin/linker64; '
    'ls -l /lib/ld-linux-aarch64.so.1 /lib/aarch64-linux-gnu/libvulkan.so.1 '
    '/usr/lib/aarch64-linux-gnu/libvulkan.so.1 /etc/vulkan/icd.d /vendor/etc/vulkan/icd.d '
    '/tmp/.X11-unix /data/local/tmp/.X11-unix /run/user/2000 /dev/dri; '
    'printenv DISPLAY; printenv WAYLAND_DISPLAY; command -v vulkaninfo; service check SurfaceFlinger')
instance = sorted(e['extensionName'] for e in j['extensions'])
devices = []
for d in j['devices']:
    v = int(d['properties']['apiVersion'])
    devices.append(dict(name=d['properties']['deviceName'], api=f'{v>>22}.{(v>>12)&1023}.{v&4095}',
        extensions=sorted(e['extensionName'] for e in d['extensions']), queues=d['queues'],
        features=d['features'], core12=d.get('core12'), core13=d.get('core13')))
report = dict(task='T2108', utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),
    serial=a.serial, identity=identity, instance_extensions=instance, devices=devices,
    absent_wsi_extensions=[e for e in ['VK_KHR_xcb_surface','VK_KHR_xlib_surface',
        'VK_KHR_wayland_surface','VK_EXT_headless_surface','VK_KHR_display'] if e not in instance],
    status='BLOCKED_UNMODIFIED_LINUX_REPLAY',
    blockers=['Existing access is Android/Bionic, not a Linux/glibc userspace; standard AArch64 glibc interpreter and Linux libvulkan.so.1 paths absent.',
        'Loader exposes Android surface WSI only; X11/Wayland/headless/display extensions absent. No DISPLAY or WAYLAND_DISPLAY in adb shell.',
        'SurfaceFlinger exists, but no ANativeWindow is supplied by the existing adb shell bank; no surface/swapchain/presentation was created.'],
    limits=['vkjson enumerates through Android GPU service, not the E2 Linux executable; device creation and rendering are not validated.',
        'Offscreen Android-native adaptation may be possible but is outside this task; full E2 feature contract still needs comparison.'],
    raw_sha256=hashlib.sha256(raw.encode()).hexdigest())
(out/'vkjson.json').write_text(raw, encoding='utf-8')
(out/'commands.json').write_text(json.dumps(records,indent=2),encoding='utf-8')
(out/'receipt.json').write_text(json.dumps(report,indent=2),encoding='utf-8')
print(json.dumps(dict(status=report['status'],devices=[(d['name'],d['api']) for d in devices],
    absent_wsi_extensions=report['absent_wsi_extensions']),indent=2))
