"""ARM QEMU execution of E1 hash-bound directed candidate, without host test reruns."""
from pathlib import Path
import subprocess,json,hashlib,tarfile,io,sys
R=Path('/mnt/v/masseffect/me1-sw2');W=Path(__file__).resolve().parents[2];mode=sys.argv[1] if len(sys.argv)>1 else 'diagnose';assert mode in ['diagnose','lossless'];O=R/('out/t2495-qemu-'+mode);O.mkdir(exist_ok=True);B=Path('/tmp/me1-build/t2495/qemu-'+mode);B.mkdir(parents=True,exist_ok=True)
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
tool=Path('/tmp/me1-build/t2495/toolchain');tool.mkdir(parents=True,exist_ok=True)
package=R/'out/t2495-compose22/libstdc++-13-dev-arm64-cross.deb'
if not (tool/'extracted/usr/aarch64-linux-gnu/include/c++/13/aarch64-linux-gnu/bits/c++config.h').exists():subprocess.run(['dpkg-deb','-x',str(package),str(tool/'extracted')],check=True)
e=json.loads((W/'metadata/tasks/T2486/candidate-evidence.json').read_text());source=R/'out/t2486/candidate-bank.cpp';assert sha(source)==e['files']['candidate-bank.cpp']['sha256']
data=subprocess.check_output(['git','--git-dir='+str(R/'.git'),'archive','1c0a009c','renderer/base133/layers/01'])
with tarfile.open(fileobj=io.BytesIO(data)) as t:t.extractall(B,filter='data')
original=source;old=' assert(nt>=3 && batches>0 && T2217::Lost()==0 && probes==0);'
new=r' fprintf(stderr,"OBS nt=%u batches=%llu Lost=%llu probes=%u Attempts=%llu Reserved=%llu\n",nt,(unsigned long long)batches,(unsigned long long)T2217::Lost(),probes.load(),(unsigned long long)T2217::Attempts(),(unsigned long long)T2217::Reserved());'+"\n assert(T2217::Attempts()==T2217::Reserved()+T2217::Lost());assert(T2217::Consumed()==T2217::Reserved());assert(T2217::Sealed());assert(nt>=3);assert(batches>0);assert(T2217::Lost()==0);assert(probes==0);"
text=source.read_text();assert text.count(old)==1;text=text.replace(old,new);source=B/'observed-bank.cpp';source.write_text(text)
header=B/'renderer/base133/layers/01/t2217_trace.h';before=sha(header)
if mode=='lossless':
 text=header.read_text();needle=' bool Push(Event e){';assert text.count(needle)==1
 text='#include <mutex>\n'+text.replace(needle,' std::mutex observation_writer_mutex;\n bool Push(Event e){std::lock_guard observation_lock(observation_writer_mutex);')
 header.write_text(text)
cmd=['clang++-19','--target=aarch64-linux-gnu','--gcc-toolchain=/usr','-isystem',str(Path('/tmp/me1-build/t2495/toolchain')/'extracted/usr/aarch64-linux-gnu/include/c++/13'),'-isystem',str(Path('/tmp/me1-build/t2495/toolchain')/'extracted/usr/aarch64-linux-gnu/include/c++/13/aarch64-linux-gnu'),'-L'+str(Path('/tmp/me1-build/t2495/toolchain')/'extracted/usr/lib/gcc-cross/aarch64-linux-gnu/13'),'-DT2217_TRACE=1','-std=c++23','-O1','-g','-pthread','-static','-I'+str(B/'renderer/base133/layers/01'),str(source),'-o',str(B/'candidate')]
rows=[]
for i,c in enumerate([cmd,['qemu-aarch64-static','-cpu','max',str(B/'candidate')]]):
 p=subprocess.run(c,capture_output=True,text=True,timeout=120);(O/f'qemu-{i}.log').write_text(p.stdout+p.stderr);print(i,p.returncode,p.stdout[-2500:],p.stderr[-2000:] if p.returncode else '',flush=True);rows.append(dict(command=c,returncode=p.returncode));
 if p.returncode:break
(O/'qemu.json').write_text(json.dumps(dict(task='T2495',status='PASS_ARM_QEMU_DIRECTED_CANDIDATE' if all(x['returncode']==0 for x in rows) else 'FAIL_OBSERVATION_DIAGNOSTIC',mode=mode,original_source_sha256=sha(original),original_trace_header_sha256=before,observed_trace_header_sha256=sha(header),observation_patch='Only terminal counters/four assertions; lossless mode additionally serializes trace writers in fixture header. No candidate binary or production source changed.',commands=rows,source_sha256=sha(source),binary_sha256=sha(B/'candidate') if (B/'candidate').exists() else None,toolchain_package_sha256=sha(package),limits=['Real FIFO/capture/publication/worker and present prefix, controlled PM4; no Vulkan output or full-game QEMU claim','E1 host sanitizer banks not rerun; this is fresh ARM execution','No timing/performance inference, no GPU resource/indirect full-parser coverage','Lossless fixture trace serializes writers: does not certify production MPSC sensor losslessness or weak-memory timing']),indent=2)+'\n')

raise SystemExit(0 if all(x['returncode']==0 for x in rows) else 1)
