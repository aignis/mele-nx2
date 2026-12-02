"""Actual savedata provider contracts through OFF/ON effective HLE frame."""
from pathlib import Path
import subprocess,sys,json,hashlib,time
import resource
resource.setrlimit(resource.RLIMIT_CORE,(0,0))
P=Path;tmp=P('/tmp/me1-build/t1987');out=P('/mnt/v/masseffect/me1-sw2/out/t1987-hle-routing');S=out.parents[1].parent/'122-savedata-real/source';eff=P('/mnt/v/masseffect/wt-e1-plan-runtime');h=P('/home/icasula/e2-t1173-hle-indexed')
S=P('/mnt/v/masseffect/me1-sw2/out/122-savedata-real/source')
def run(n,c):
 p=subprocess.run(list(map(str,c)),capture_output=True,text=True,timeout=180);(out/(n+'.log')).write_text(p.stdout+p.stderr);assert p.returncode==0,(n,p.stderr[-2000:]);return p
flags=['-O1','-g','-pthread','-fsanitize=address,undefined','-ffunction-sections','-fdata-sections']
codec=eff/'runtime/switch/savedata'
incs=['-I'+str(p) for p in [codec/'psf_upstream',codec,S,eff/'runtime/bare',eff/'runtime/switch/source',h/'runtime/bare',h/'runtime/switch/source',h/'out/codex-imports/final']]
objs=[]
actual=codec/'lift_savedata.c'
for src in [actual,codec/'lift_savedata_psf.cpp',codec/'psf_upstream/psf.cpp',eff/'runtime/switch/source/lift_sync.c',eff/'runtime/bare/libm_shims.c']:
 obj=tmp/('real-'+src.name+'.o');cpp=src.suffix=='.cpp';run('real-build-'+src.name,['g++' if cpp else 'gcc','-std=c++23' if cpp else '-std=gnu11',*flags,*incs,'-DME1_SERVICE_TEST','-DLIFT_SYNC_CHECKS','-DME1_HOST_BENCH','-DLIFT_VIDEOCORE','-c',src,'-o',obj]);objs.append(obj)
f=(h/'runtime/host/test_hle_indexed.c').read_text().split('extern unsigned long hle_test_comparisons;')[0]
f=f.replace('static uint64_t call(', 'static uint64_t bridge_call(').replace('assert(call(', 'assert(bridge_call(')
f=f.replace('STUB(me1_gnm_dispatch)','int me1_gnm_dispatch(const char*n,const uint64_t*a,uint64_t*r){return 0;}')
check=(S/'check.c').read_text();check=check.replace('static uint8_t g[8192];','#define g guest').replace('sizeof g','8192')
a=check.index('static uint64_t call(');b=check.index('\nint main',a)
check=check[:a]+'static uint64_t call(const char*n,uint64_t x,uint64_t y,uint64_t z,uint64_t w){uint64_t a[38]={0};a[5]=x;a[4]=y;a[3]=z;a[2]=w;LiftHleResult result={0};return hle_dispatch_frame(n,a,&result);}\n'+check[b:]
check=check.replace('assert(argc==3);','guest=mmap(NULL,3584ull*1024*1024,PROT_READ|PROT_WRITE,MAP_PRIVATE|MAP_ANONYMOUS|MAP_NORESERVE,-1,0);assert(guest!=MAP_FAILED);assert(argc==3);').replace('"sceSaveDataMount2",8190,','"sceSaveDataMount2",3584ull*1024*1024-2,')
(tmp/'real-fixture.c').write_text(f+'\n'+check)
run('real-fixture-build',['gcc',*flags,*incs,'-c',tmp/'real-fixture.c','-o',tmp/'real-fixture.o'])
sys.path.insert(0,str(S.parent/'recipe'));from fixtures import PIXEL,seed,check as check_files
for mode in ['baseline','candidate']:
 text=(tmp/(mode+'-shim.c')).read_text().replace('__asm__ volatile("mrs %0, cntfrq_el0" : "=r"(f));','f=1000000000;').replace('__asm__ volatile("mrs %0, cntvct_el0" : "=r"(c));','c=0;')
 (tmp/'native-shim.c').write_text(text)
 obj=tmp/('real-shim-'+mode+'.o');run('real-shim-'+mode,['gcc',*flags,*incs,'-DME1_SERVICE_TEST','-DLIFT_SYNC_CHECKS','-DME1_HOST_BENCH','-DLIFT_VIDEOCORE','-c',tmp/'native-shim.c','-o',obj])
 exe=tmp/('real-'+mode);run('real-link-'+mode,['g++',*flags,*objs,obj,tmp/'real-fixture.o','-Wl,--wrap=write,--wrap=fsync,--gc-sections','-o',exe])
 d=tmp/('save-'+mode+'-'+str(time.time_ns()));app=d/'app0/sce_sys';app.mkdir(parents=True);(app/'save_data.png').write_bytes(PIXEL)
 for phase in ['write','read']:run('real-'+mode+'-'+phase,[exe,phase,d])
 check_files(d)
 d=tmp/('errors-'+mode+'-'+str(time.time_ns()));(d/'app0/sce_sys/save_data.png').mkdir(parents=True);run('real-'+mode+'-errors',[exe,'errors',d])
 print('PASS actual savedata',mode,'write/read/errors/PSF/COPY_ICON through effective frame',flush=True)
(out/'savedata-results.json').write_text(json.dumps(dict(status='PASS',scope='Actual provider + PSF through OFF/ON effective HLE frame; separate pristine roots. Writer/new reader/errors, independent file validation. Identical scripted prestate/arguments; timestamps not compared raw.',sources={str(p):hashlib.sha256(p.read_bytes()).hexdigest() for p in [actual,codec/'lift_savedata_psf.cpp',codec/'psf_upstream/psf.cpp',S/'check.c']}),indent=2))
