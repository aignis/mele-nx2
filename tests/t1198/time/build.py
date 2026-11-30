from pathlib import Path
import subprocess,json,hashlib
R=Path(__file__).resolve().parents[3];T=Path(__file__).resolve().parent;O=R/'out/t1198/time-build';O.mkdir(parents=True,exist_ok=True)
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
v=json.loads(Path('/home/icasula/e2-t1178-hle-thor/out/t1178/build-case/build.json').read_text())['variants']['control'];assert sha(v['binary'])==v['sha256']
commands=[]
def run(c):
 commands.append(c)
 with (O/'build.log').open('a') as f:subprocess.run(c,check=True,stdout=f,stderr=subprocess.STDOUT)
source=Path('/home/icasula/me1-permanent/switch-two-core-corpus/b1/sources/code_139.s');s=source.read_text()
for marker,kind in [('L_fn_0x6da3a0_loc_0x6da47d:',1),('    // 0x6da48c: TEST EAX, EAX',2),('L_fn_0x6da3a0_loc_0x6da490:',3)]:
 assert s.count(marker)==1
 # Hooks leave every original guest instruction intact.
 s=s.replace(marker,marker+'\n    stp x29,x30,[sp,#-16]!\n    bl time_bridge_'+str(kind)+'\n    ldp x29,x30,[sp],#16') if marker.endswith(':') else s.replace(marker,'    stp x29,x30,[sp,#-16]!\n    bl time_bridge_'+str(kind)+'\n    ldp x29,x30,[sp],#16\n'+marker)
(O/'code_139.s').write_text(s)
for name,path in [('code_139',O/'code_139.s'),('observer',T/'observer.S'),('trace',T/'trace.c')]:run(['aarch64-linux-gnu-gcc','-O2','-g','-march=armv8.4-a','-Wall','-Wextra','-c',str(path),'-o',str(O/(name+'.o'))])
link=v['commands'][1][:]
for suffix,renames in [('perturb.o',['__wrap_hle_dispatch_frame=base_hle','__wrap_pthread_mutex_lock=base_lock','__wrap_pthread_mutex_unlock=base_unlock']),('capture.o',['__wrap_me1_diag_block=base_diag','t899_flip=base_flip','__wrap_me1_gnm_dispatch=base_gnm'])]:
 old=next(x for x in link if x.endswith('/'+suffix));out=O/suffix;run(['aarch64-linux-gnu-objcopy']+sum([['--redefine-sym',x] for x in renames],[])+[old,str(out)]);link[link.index(old)]=str(out)
old=next(x for x in link if x.endswith('/code_139.o'));link[link.index(old)]=str(O/'code_139.o');link[link.index('-o')+1]=str(O/'lift-host');link=[('-Wl,-Map='+str(O/'link.map')) if x.startswith('-Wl,-Map=') else x for x in link];link+=['-Wl,--wrap=main',str(O/'trace.o'),str(O/'observer.o')];run(link)
(O/'build.json').write_text(json.dumps(dict(binary=str(O/'lift-host'),sha256=sha(O/'lift-host'),commands=commands,reference_sha256=v['sha256'],bank='85863e1b',source_sha256=sha(source),unchanged_inputs={x:sha(x) for x in link if x.endswith(('.o','.a')) and not x.startswith(str(O))}),indent=2)+'\n');print('BUILD PASS',O)
