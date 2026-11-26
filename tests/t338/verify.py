import argparse,json,hashlib,subprocess,re
from pathlib import Path
p=argparse.ArgumentParser();p.add_argument('--root',type=Path,required=True);a=p.parse_args();r=Path(__file__).resolve().parents[2]
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
run=next(a.root.glob('run-*'));rows=json.loads((run/'results.json').read_text());assert len(rows)==4 and all(x['rc']==0 and not x['oom'] for x in rows)
logs=[];png=[]
for p in sorted(run.glob('*/run.log')):
 s=p.read_text();assert 'T331_M1_PASS flushed=1 pending_before=4096 pending_after=0' in s;assert 'T331_DRAIN_PASS before=67108864 after=0' in s
 assert not re.search(r'event=destroy|event\s+destroy',s)
 logs.append(dict(path=str(p),sha256=sha(p),destroy_events=0,markers=[l for l in s.splitlines() if 'PASS' in l and ('331_' in l or 'NRO31_' in l)]))
for mode in ['alias','protected']:
 for p in sorted((run/('on-'+mode)).glob('present-*.png')):
  assert p.read_bytes()==(run/('off-'+mode)/p.name).read_bytes();png.append(dict(mode=mode,name=p.name,sha256=sha(p)))
assert len(png)==6
lib=a.root/'library/libshadps4_videocore_sw2.a';m=json.loads((lib.parent/'manifest.json').read_text());assert sha(lib)==m['archive_sha256']
ar='/opt/devkitpro/devkitA64/bin/aarch64-none-elf-ar';member='src__video_core__renderer_vulkan__vk_master_semaphore.cpp.o';assert member in m['changed_members']
assert subprocess.check_output([ar,'p',str(lib),member])==(lib.parent/member).read_bytes()
symbols=subprocess.check_output(['/opt/devkitpro/devkitA64/bin/aarch64-none-elf-nm','-C',str(lib.parent/member)],text=True);assert sum(' T Vulkan::MasterSemaphore::Wait(' in l for l in symbols.splitlines())==2
platform='platform.o';assert platform in m['changed_members']
assert subprocess.check_output([ar,'p',str(lib),platform])==(lib.parent/platform).read_bytes()
syms=subprocess.check_output(['/opt/devkitpro/devkitA64/bin/aarch64-none-elf-nm','-C',str(lib.parent/platform)],text=True);assert 't33_fatal' in syms
scheduler=lib.parent/'src__video_core__renderer_vulkan__vk_scheduler.cpp.o'
assert 't33_submit' in subprocess.check_output(['/opt/devkitpro/devkitA64/bin/aarch64-none-elf-nm',str(scheduler)],text=True)
b=r/'renderer/switch_videocore/nro32';assert not any('Snapshot' in l and 'destroy' in l for p in b.rglob('*.cpp') for l in p.read_text().splitlines())
e=dict(status='PASS',ring='tests/t338/test_ring.py',base='51b30b7f',library=m,rows=rows,logs=logs,png=png,m1='First allocation result injected OOM; actual GPU timeline wait and deferred resource release (4096-byte test pending counter attached to that resource). Actual bounded MasterSemaphore overload returns VK_TIMEOUT with no abort or tick advancement.',drain='Real GPU resource deferred: bound vertex epoch prevents Flush and wait; next safe boundary drains 64 MiB. Pop preserves bound epoch across its own epoch update.',textures='Extracted actual clean_up lambda plus shared production thresholds: 1 GiB keeps image; 1536 MiB evicts eligible image.',callers='Production: Rasterizer::OnSubmit (vk_rasterizer.cpp:401). Additional invocations are test banks.',destroy_events=0,scope='Native T8/lavapipe; no QEMU or physical Switch test.')
(r/'tests/t338/evidence.json').write_text(json.dumps(e,indent=2)+'\n');print('T338_ALL_PASS',sha(lib))
