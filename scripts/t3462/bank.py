"""T3317 rasterizer recipe on T3457 real producer bank; no Switch object changes."""
from pathlib import Path
import subprocess,json,hashlib,os,struct,zlib
W=Path(__file__).resolve().parents[2];R=Path('/mnt/v/masseffect/me1-sw2');O=R/'out/t3462';O.mkdir(exist_ok=True)
G=['git','--git-dir='+str(R/'.git')]
def blob(c,p):return subprocess.check_output(G+['show',c+':'+p]).decode('utf-8-sig')
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
sel=R/'out/t3457/link-selection.json';selection=json.loads(sel.read_text());nro=R/'out/t3457/T3457-JOINT-ME1.nro';expected='24da1132807b6817baf1dc65cb46b7cacdb7f7735294e2729ee1d616697ad809';assert sha(nro)==expected
identity=json.loads((R/'out/t3457/bank-identity.json').read_text());os.environ.update(T3457_BUILD=identity['build'],T3457_RUN=identity['run'])
# Extract all selected overlay/rasterizer inputs from their actual build receipts.
pinned={};bound=[]
for row in selection['objects']:
 if row['member'] not in ['lift_overlay.o','backend.cpp.o','lift_capture_exit.o','lift_off_bench.o','lift_capture_context.o']:continue
 assert sha(row['path'])==row['sha256'] and sha(row['receipt'])==row['receipt_sha256']
 rec=json.loads(Path(row['receipt']).read_text());bound.append(row)
 for unit in rec['sources']+rec['headers']:
  gp=unit.get('git_path','')
  if gp.startswith('runtime/switch/source/lift_') or gp.endswith(('t8_fps_hud.h','t8_hud_measurements.h','t8_diag_switches.h')):
   data=subprocess.check_output(G+['show',unit['commit']+':'+gp]);assert hashlib.sha256(data).hexdigest()==unit['sha256_after'];pinned[gp]=(unit['commit'],data)
# Original generator is reused, with bank-only rasterization calls and isolated outputs.
s=blob('48f7a757','scripts/t3453/bank.py').replace("O=R/'out/t3453/producer'","O=R/'out/t3462/producer'").replace("B=Path('/tmp/me1-build/t3453/producer')","B=Path('/tmp/me1-build/t3462/producer')").replace("'entrega/3453-producer-wiring'","'48f7a75722384b72146a938c734c8f4721d2c723'").replace("'scripts/t3453/producer.cpp'","'scripts/t3457/producer.cpp'")
# T3317's exact production-function extraction and pixel copy recipe.
def function(text,name):
 a=text.index(name);a=text.rfind('\n',0,a)+1;b=text.index('{',a);i=b+1;depth=1
 while depth:depth+=(text[i]=='{')-(text[i]=='}');i+=1
 return text[a:i]
source=pinned['runtime/switch/source/lift_overlay.c'][1].decode()
facade=blob('019bf319','scripts/t3237/hud_facade.cpp').replace('extern "C" {','extern "C" {\n#include "lift_capture_context.h"\n#include "lift_capture_exit.h"\n#include "lift_off_bench.h"\nunsigned bank_mode(void);\nint lift_overlay_capture_lines(char*,size_t,uint64_t);').replace('return 1;}','return bank_mode();}')
a=source.index('/* T3260:');b=source.index('static int config_error(',a)
facade+=source[a:b]+function(source,'void lift_overlay_get_hud_lines(')+'\n}\n'
recipe=blob('a4f63e6c','scripts/t3317/bank.py');visual=recipe.split('(B/\'visual.cpp\').write_text(r"""',1)[1].split('""")',1)[0]
visual=visual.replace('extern "C" {','extern "C" {').replace('const char* lift_r0v3_status_text(){return "Marcar tramo [A]";}','').replace('const char* lift_scene_status_text(){return "";}','')
# Names per call preserve progress and phase captures rather than overwrite images.
visual=visual.replace('char path[80];snprintf(path,sizeof path,"%s.ppm",label);','static unsigned ordinal;char path[80];snprintf(path,sizeof path,"%02u-%s.ppm",ordinal++,label);')
visual=visual.replace('auto r=hud.cached_rect;assert(r.w&&r.h);','auto r=hud.cached_rect;assert(r.w&&r.h&&r.x+r.w<=1280&&r.y+r.h<=720);')
inject='''
for gp,(rev,data) in pinned.items():
 dest=S/gp;dest.parent.mkdir(parents=True,exist_ok=True);dest.write_bytes(data);pins[gp]=rev
(B/'facade.cpp').write_text(facade);(B/'visual.cpp').write_text(visual)
p=S/'scripts/t3457/producer.cpp';t=p.read_text();t=t.replace('static void hud(uint64_t ms){','extern "C" void bank_draw(const char*,uint64_t);\\nstatic void hud(uint64_t ms){bank_draw("phase",ms);')
t=t.replace('lift_off_bench_poll(101000);','lift_off_bench_poll(101000);bank_draw("transition",101000);')
p.write_text(t)
'''
s=s.replace('probe=B/',inject+'\nprobe=B/',1)
s=s.replace("inc=['-I'", "CPP += [B/'facade.cpp',B/'visual.cpp']\ninc=['-I'",1)
s=s.replace("'-I'+str(S/'runtime/switch/profiler')","'-I'+str(S/'runtime/switch/profiler'),'-I'+str(S/'renderer/switch_videocore/include'),'-I/usr/include'")
if not os.environ.get('T3462_IMAGES_ONLY'):
 exec(compile(s,'T3462 reused producer generator','exec'),globals())
O=R/'out/t3462'
images=[]
for ppm in (O/'producer').rglob('*.ppm'):
 if ppm.name=='scene.ppm':continue
 raw=ppm.read_bytes().split(b'\n',3)[3];scan=b''.join(b'\0'+raw[y*3840:(y+1)*3840]for y in range(720))
 def chunk(k,v):return struct.pack('>I',len(v))+k+v+struct.pack('>I',zlib.crc32(k+v)&0xffffffff)
 png=b'\x89PNG\r\n\x1a\n'+chunk(b'IHDR',struct.pack('>IIBBBBB',1280,720,8,2,0,0,0))+chunk(b'IDAT',zlib.compress(scan))+chunk(b'IEND',b'')
 target=R/'out/png'/('t3462-'+expected[:12]+'-'+ppm.relative_to(O/'producer').parts[0]+'-'+ppm.stem+'.png');target.write_bytes(png);images.append(dict(path=str(target),sha256=sha(target),original_ppm=str(ppm)))
assert sha(nro)==expected
(O/'visual-binding.json').write_text(json.dumps(dict(task='T3462',status='BANK_IMAGES_PENDING_INSPECTION',nro=str(nro),nro_sha256=expected,selection_sha256=sha(sel),objects=bound,images=images,limits='Source-equivalent ARM64 Linux rasterization with actual producer; controlled OS/GPU/time, no Switch object or NRO execution. Bank-only facade selects closed menu and HUD mode 0; selected rasterizer still appends measurement lines. Presentation acknowledgement is rasterizer callback, not physical scanout.'),indent=2))
print('Generated',len(images),'bound images')

import tarfile
B=Path('/tmp/me1-build/t3462/producer')
with tarfile.open(O/'bank-sources.tar.gz','w:gz') as archive:
 for path in [B/'source',B/'facade.cpp',B/'visual.cpp',B/'exit_probe.c']:
  archive.add(path,arcname=path.name)
rows=[]
for gp,(rev,data) in pinned.items():
 path=B/'source'/gp
 assert path.read_bytes()==data
 rows.append(dict(path=gp,commit=rev,sha256=sha(path)))
(O/'selected-visual-sources.json').write_text(json.dumps(rows,indent=2))
