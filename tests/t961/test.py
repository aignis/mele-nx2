from pathlib import Path
import subprocess
r=Path(__file__).resolve().parents[2];o=r/'out/t961';o.mkdir(parents=True,exist_ok=True)
subprocess.run(['g++','-std=c++20','-Wall','-Wextra','-Werror','-I'+str(r/'renderer/switch_videocore/include'),str(r/'tests/t961/states.cpp'),'-o',str(o/'states')],check=True)
with (o/'states.log').open('w') as log:subprocess.run([str(o/'states')],stdout=log,stderr=log,check=True)
s=(r/'renderer/switch_videocore/abi/backend.cpp').read_text();init=s[s.index('extern "C" int lift_vc_init('):s.index('extern "C" int lift_vc_init(')+8000]
assert init.index('make_unique<Vulkan::Swapchain>')<init.index('T791::Observe observe(startup_progress,next.get())')<init.index('make_unique<Vulkan::Rasterizer>')
assert init.index('require(next->startup_final')<init.index('context=std::move(next)')
callback=s[s.index('static void startup_progress'):s.index('T8::InvalidationQueue invalidations;')]
assert 'lift_vc_' not in callback and 'scheduler.Finish()' in callback and 'swapchain.Present()' in callback
assert 'startup || T8::FpsHud::IsEnabledByEnv()' in s
assert s.index('c.presents.Presented();')<s.index('c.startup_hud.reset();')
rt=(r/'runtime/switch/source/runtime_lift.c').read_text()
assert rt.index('lift_gfx_install(guest,')<rt.index('CACHE_PREP phase=guest_start')<rt.index('threadCreate(&t, runtime_thread')
print('PASS states, exact counts, observer cleanup, startup presentation and guest release ordering')

subprocess.run(['g++','-std=c++20','-O2','-I'+str(r/'renderer/switch_videocore/include'),'-I/home/icasula/e3-t5-f952-20261123/upstream/externals/vulkan-headers/include',str(r/'tests/t961/raster.cpp'),'-o',str(o/'raster')],check=True)
subprocess.run([str(o/'raster'),str(o/'partial.ppm')],check=True)
print('PASS real HUD font raster with configurable HUD disabled; bounds guards intact')
