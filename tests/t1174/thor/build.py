"""Frozen batch2 objects on unchanged canonical T1178 Thor bank. Host boot/path only."""
from pathlib import Path
import json,hashlib,subprocess,shutil
R=Path(__file__).resolve().parents[3];T=Path(__file__).resolve().parent
P=Path('/mnt/v/masseffect/me1-sw2/out/t1174/34ed75a7');O=R/'out/t1174-thor-build';O.mkdir(parents=True,exist_ok=False)
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
receipt=json.loads((P/'receipt.json').read_text())
for n,v in receipt['artifacts'].items():assert sha(P/n)==v['sha256'],n
prior=Path('/home/icasula/e2-t1178-hle-thor/out/t1178/build-case/build.json');v=json.loads(prior.read_text())['variants']['control'];assert sha(v['binary'])==v['sha256']
commands=[]
def run(c):
 commands.append(c)
 with (O/'build.log').open('a') as f:subprocess.run(c,check=True,stdout=f,stderr=subprocess.STDOUT)
src=(P/'sources/runtime/switch/source/lift_cpp_core_select.c').read_text().replace('sdmc:/me1/cpu-core.txt','/data/local/tmp/me1-bank/t1174-cpu-core.txt').replace('sdmc:/me1/cpu-access.txt','/data/local/tmp/me1-bank/t1174-cpu-access.txt')
(O/'select.c').write_text(src)
(O/'boot.c').write_text('extern void lift_cpp_core_boot(void); extern int __real_main(int,char**); int __wrap_main(int n,char**v){lift_cpp_core_boot();return __real_main(n,v);}')
for n in ['select','boot']:run(['aarch64-linux-gnu-gcc','-O2','-I'+str(P/'sources/runtime/switch/source'),'-c',str(O/(n+'.c')),'-o',str(O/(n+'.o'))])
link=v['commands'][1][:];old=next(x for x in link if x.endswith('/code_125.o'));link[link.index(old)]=str(P/'switch/code_125.o');link[link.index('-o')+1]=str(O/'lift-host');link=[('-Wl,-Map='+str(O/'link.map')) if x.startswith('-Wl,-Map=') else x for x in link]
# Do not link packaged select.o: host pathname is the only adaptation in select.c.
link+=['-Wl,--wrap=main',str(O/'select.o'),str(O/'boot.o')]+[str(P/'switch'/n) for n in ['f_core.o','f_adapter.o','prefix_core.o','prefix_adapter.o']]
run(link)
unchanged={x:sha(x) for x in v['commands'][1] if x.endswith(('.o','.a')) and x!=old}
# Identical canonical resolver probe used by T1178.
s=Path(v['commands'][0][v['commands'][0].index('-c')+1]).read_text();body=s[s.index('#define SH_PATH_MAX'):s.index('/* ---- Fios2 files:')];lower=s[s.index('static int fios_lower'):s.index('\n',s.index('static int fios_lower'))];fl=s[s.index('static int fl_norm(const char *p,'):s.index('static int fl_is_dir(const char *path) {')]
(O/'resolver.h').write_text('extern const char filelist_start[], filelist_end[];\n'+body+lower+'\n'+fl)
objs=[x for x in v['commands'][1] if x.endswith(('/filelist_blob.o','/lift_hle_platform.o'))]
run(['aarch64-linux-gnu-gcc','-O2','-static','-ffunction-sections','-fdata-sections','-I'+str(O),str(T/'io_probe.c'),*objs,'-Wl,--gc-sections','-o',str(O/'io-probe')])
variants={'reference':dict(binary=v['binary'],sha256=v['sha256'],selection='arm64')}
for n,sel in [('off','arm64'),('core','cpp'),('prefix','prefix')]:variants[n]=dict(binary=str(O/'lift-host'),sha256=sha(O/'lift-host'),selection=sel)
for n,d in variants.items():d.update(manifest=str(O/'build.json'),remote='/data/local/tmp/me1-bank/t1174-'+('reference' if n=='reference' else 'candidate'))
(O/'build.json').write_text(json.dumps(dict(variants=variants,commands=commands,unchanged_link_inputs=unchanged,replaced_original_object=dict(path=old,sha256=sha(old)),package_sha256=sha(P/'receipt.json'),bank_commit='85863e1b',limits=['Native bank adaptation of reference84, not the Switch NRO binary.','Host selector path and pre-main boot differ; guest payload objects are exact frozen package bytes.','VC mock and silent audio; no Switch validation.']),indent=2)+'\n')
print('BUILD PASS',O,flush=True)
